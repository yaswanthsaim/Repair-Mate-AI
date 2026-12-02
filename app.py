"""RepairMate AI - Streamlit app: Gemini Vision inference for household repair guidance.

Run:  pip install -r requirements.txt
      streamlit run app.py
API key: paste it in the sidebar, or set GEMINI_API_KEY (env var or .streamlit/secrets.toml).
Without a key the app uses a built-in offline guide (text description only).
"""
import io
import json
import os
import re
from datetime import datetime

import requests
import streamlit as st
from PIL import Image, ImageOps

st.set_page_config(page_title="RepairMate AI", page_icon="🔧", layout="wide")

DEFAULT_MODEL = "gemini-2.5-flash"
CATEGORIES = ["Not sure", "Plumbing", "Electrical", "Furniture", "Walls and ceilings", "Doors and windows", "Appliances"]

HAZARD = {
    "gas": re.compile(r"gas (leak|smell)|smell[s]? (of |like )?(gas|rotten egg)|rotten egg|\blpg\b", re.I),
    "structural": re.compile(r"sagging ceiling|ceiling (is )?(sagging|bulging|collaps)|bulging wall|foundation|structural|wide crack|large crack|asbestos", re.I),
    "electrical": re.compile(r"spark|scorch|burn(t|ing|ed)?\s+(smell|plastic|mark)|smell[s]? (like )?burn|melt(ed|ing)|exposed wire|bare wire|loose wire|electric(al)? shock|electrocut|breaker (keeps |is )?trip|keeps tripping|fuse box|short.?circuit|smok(e|ing)", re.I),
}
HAZARD_INFO = {
    "gas": ("Possible gas leak", "Gas leaks can cause fire, explosion or poisoning.",
            ["Put out flames; do not touch electrical switches", "Shut the gas valve if it is quick and safe", "Open doors and windows and leave the area", "Call your gas supplier's emergency line from outside"]),
    "electrical": ("Electrical fault", "Damaged sockets and wiring can cause shock or fire.",
                   ["Switch off the main breaker without touching the damaged part", "Do not use that socket or switch", "Keep flammable items and children away", "Book a licensed electrician"]),
    "structural": ("Possible structural damage", "Large cracks or sagging ceilings can signal a structural problem.",
                   ["Clear people from beneath the damage", "Photograph and measure the crack", "Turn off water to the area if it is wet", "Call a structural engineer"]),
}

# (title, keywords, severity, difficulty, summary, tools, steps)
KB = [
    ("Dripping tap", ["drip", "tap", "faucet", "washer"], "minor", "easy",
     "Usually a worn washer, O-ring or cartridge.", ["Spanner", "Screwdriver", "Replacement washer or cartridge"],
     ["Close the isolation valve", "Remove the handle and spindle", "Replace the washer or cartridge", "Reassemble and test"]),
    ("Slow or clogged drain", ["drain", "clog", "blocked", "gurgl", "sink"], "minor", "easy",
     "Hair, grease or soap build-up in the trap or pipe.", ["Gloves", "Plunger", "Bucket", "Drain snake"],
     ["Remove visible debris", "Flush with hot water", "Plunge 15-20 times", "Clean the U-bend trap"]),
    ("Running toilet", ["toilet", "cistern", "flush", "float"], "minor", "easy",
     "Worn flapper seal or a float set too high.", ["Replacement flapper"],
     ["Turn off the toilet water valve", "Lower the float", "Adjust chain slack", "Replace the flapper and test"]),
    ("Wall crack or hole", ["wall", "crack", "hole", "plaster", "peeling"], "minor", "easy",
     "Hairline cracks and small holes are usually cosmetic.", ["Putty knife", "Filler", "Sandpaper", "Paint"],
     ["Clean the area", "Fill with filler", "Sand smooth when dry", "Prime and paint"]),
    ("Squeaky or loose door", ["door", "hinge", "squeak", "creak", "latch"], "minor", "easy",
     "Dry hinges or loose screws.", ["Screwdriver", "Lubricant"],
     ["Tighten hinge screws", "Lubricate hinge pins", "Sand any rubbing edge", "Check latch alignment"]),
    ("Wobbly furniture", ["chair", "table", "wobbl", "leg", "shelf", "drawer"], "minor", "easy",
     "Loose screws or dried glue in joints.", ["Screwdriver", "Wood glue", "Clamps"],
     ["Find the loose joint", "Tighten hardware", "Re-glue and clamp", "Level with felt pads"]),
]

PROMPT = """You are RepairMate AI, a careful home-repair assistant for non-experts.
Look at the photo (if provided) and the description. Identify the object and visible damage or likely fault, then give safe, simple troubleshooting and repair steps.
SAFETY: if the fault involves mains electricity, wiring, sockets, gas, fire/burning smell, structural damage, or anything that could injure the user, set hazardous=true and callProfessional=true, and give only immediate safety actions instead of repair steps.
If the image is unclear, say so and lower confidence.
Category chosen by user: {category}
User description: {desc}
Reply with ONLY valid JSON, no markdown:
{{"object": str, "damage": str, "confidence": 0-100, "severity": "minor"|"moderate"|"serious", "difficulty": "easy"|"medium"|"hard", "time": str, "hazardous": bool, "hazardReason": str, "summary": str, "causes": [str], "tools": [str], "safety": [str], "steps": [{{"title": str, "detail": str}}], "callProfessional": bool, "professionalWhen": str}}"""


def prepare_image(file) -> bytes:
    img = ImageOps.exif_transpose(Image.open(file)).convert("RGB")
    img.thumbnail((1280, 1280))
    buf = io.BytesIO()
    img.save(buf, "JPEG", quality=85)
    return buf.getvalue()


@st.cache_data(show_spinner=False, ttl=3600)
def gemini_infer(key: str, model: str, desc: str, category: str, img_bytes: bytes | None) -> dict:
    import base64
    parts = [{"text": PROMPT.format(category=category, desc=desc or "(none given)")}]
    if img_bytes:
        parts.append({"inline_data": {"mime_type": "image/jpeg", "data": base64.b64encode(img_bytes).decode()}})
    body = {"contents": [{"role": "user", "parts": parts}],
            "generationConfig": {"temperature": 0.3, "responseMimeType": "application/json"}}
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    r = requests.post(url, headers={"x-goog-api-key": key, "Content-Type": "application/json"}, json=body, timeout=60)
    if r.status_code != 200:
        msg = r.json().get("error", {}).get("message", f"HTTP {r.status_code}") if r.content else f"HTTP {r.status_code}"
        raise RuntimeError(msg)
    data = r.json()
    text = "".join(p.get("text", "") for p in data["candidates"][0]["content"]["parts"])
    text = re.sub(r"```json|```", "", text).strip()
    return json.loads(text[text.index("{"): text.rindex("}") + 1])


def hazard_of(text: str):
    for k in ("gas", "structural", "electrical"):
        if HAZARD[k].search(text):
            return k
    return None


def offline_infer(text: str) -> dict:
    h = hazard_of(text)
    if h:
        title, why, steps = HAZARD_INFO[h]
        return dict(object="Household item", damage=title, confidence=80, severity="serious", difficulty="hard", time="Do not attempt",
                    hazardous=True, hazardReason=why, summary=why, causes=[], tools=[], safety=[],
                    steps=[{"title": s, "detail": ""} for s in steps], callProfessional=True, professionalWhen="Always.")
    t = text.lower()
    best, score = None, 0
    for item in KB:
        s = sum(2 for kw in item[1] if kw in t)
        if s > score:
            best, score = item, s
    if not best:
        return dict(object="Household item", damage="General household fault", confidence=30, severity="moderate", difficulty="medium", time="Varies",
                    hazardous=False, hazardReason="", summary="Could not match this from the description. Add detail or a Gemini API key so the photo can be analysed.",
                    causes=["Wear and tear", "Loose fitting", "Blockage", "Moisture"], tools=["Screwdriver", "Torch", "Gloves"], safety=["Turn off power/water before inspecting"],
                    steps=[{"title": s, "detail": ""} for s in ["Turn off power and water", "Inspect closely and take photos", "Clean and tighten fittings", "Test gently"]],
                    callProfessional=False, professionalWhen="If it involves electricity, gas, a major leak or structure.")
    title, _, sev, diff, summary, tools, steps = best
    return dict(object=title, damage=title, confidence=min(85, 45 + score * 8), severity=sev, difficulty=diff, time="15-60 minutes", hazardous=False,
                hazardReason="", summary=summary, causes=[], tools=tools, safety=["Turn off water or power to the item first"],
                steps=[{"title": s, "detail": ""} for s in steps], callProfessional=False, professionalWhen="If the simple fix does not work.")


def render(res: dict):
    st.subheader(res.get("damage", "Possible fault"))
    st.caption(res.get("object", ""))
    c1, c2, c3 = st.columns(3)
    c1.metric("Severity", str(res.get("severity", "moderate")).title())
    c2.metric("Difficulty", str(res.get("difficulty", "medium")).title())
    c3.metric("Confidence", f"{int(res.get('confidence', 0))}%")
    st.progress(max(0, min(100, int(res.get("confidence", 0)))) / 100)
    if res.get("hazardous"):
        st.error(f"**Do not repair this yourself.** {res.get('hazardReason', '')} {res.get('professionalWhen', '')}")
    elif res.get("callProfessional"):
        st.warning(f"**A professional is recommended.** {res.get('professionalWhen', '')}")
    if res.get("summary"):
        st.write(res["summary"])
    a, b = st.columns(2)
    with a:
        if res.get("causes"):
            st.markdown("**Possible causes**")
            for x in res["causes"]:
                st.markdown(f"- {x}")
    with b:
        if res.get("tools"):
            st.markdown("**Tools and parts**")
            for x in res["tools"]:
                st.markdown(f"- {x}")
    if res.get("safety"):
        st.markdown("**Safety first**")
        for x in res["safety"]:
            st.markdown(f"- {x}")
    if res.get("steps"):
        st.markdown("**What to do next**" if res.get("hazardous") else "**Step-by-step repair**")
        for i, s in enumerate(res["steps"]):
            title = s.get("title", "Step") if isinstance(s, dict) else str(s)
            detail = s.get("detail", "") if isinstance(s, dict) else ""
            st.checkbox(f"{title}" + (f" - {detail}" if detail else ""), key=f"step_{i}_{res.get('damage','')}")
    if res.get("professionalWhen") and not res.get("hazardous"):
        st.info(f"Call a professional if: {res['professionalWhen']}")


def main():
    st.title("🔧 RepairMate AI")
    st.write("Upload a photo, describe the problem, and get safe step-by-step repair guidance.")
    with st.sidebar:
        st.header("Settings")
        default_key = os.environ.get("GEMINI_API_KEY", "")
        try:
            default_key = default_key or st.secrets.get("GEMINI_API_KEY", "")
        except Exception:
            pass
        key = st.text_input("Gemini API key", value=default_key, type="password", help="Free key from aistudio.google.com")
        model = st.text_input("Model", value=DEFAULT_MODEL)
        st.caption("Mode: " + ("Gemini Vision" if key else "Offline guide (text only)"))
        st.divider()
        st.caption("General guidance only. For gas, electrical or structural faults, call a professional.")
    left, right = st.columns([1, 1.3], gap="large")
    with left:
        up = st.file_uploader("Photo of the damaged item", type=["jpg", "jpeg", "png", "webp"])
        cam = st.camera_input("...or take a photo") if st.toggle("Use camera") else None
        file = cam or up
        if file:
            st.image(file, use_container_width=True)
        category = st.selectbox("Type of item", CATEGORIES)
        desc = st.text_area("What's going wrong?", height=120, max_chars=1200, placeholder="Example: The kitchen tap drips all night even when fully closed.")
        go = st.button("Diagnose the problem", type="primary", use_container_width=True)
    with right:
        if go:
            if not file and len(desc.strip()) < 8:
                st.error("Add a photo or describe the problem in a few words.")
            else:
                text = f"{desc} {'' if category == 'Not sure' else category}"
                notice = ""
                try:
                    if key:
                        with st.spinner("Gemini is analysing..."):
                            img = prepare_image(file) if file else None
                            res = gemini_infer(key, model.strip() or DEFAULT_MODEL, desc, category, img)
                        source = f"Gemini Vision ({model})"
                    else:
                        res, source = offline_infer(text), "Offline guide"
                        if file:
                            notice = "Photo not analysed: add a Gemini API key in the sidebar."
                except Exception as e:
                    res, source = offline_infer(text), "Offline guide"
                    notice = f"Gemini failed ({e}). Showing the offline guide instead."
                h = hazard_of(text)
                if h and not res.get("hazardous"):
                    res = offline_infer(text)
                res["hazardous"] = bool(res.get("hazardous"))
                if res["hazardous"]:
                    res["callProfessional"] = True
                if notice:
                    st.warning(notice)
                render(res)
                st.caption(f"Source: {source}")
                st.session_state.setdefault("history", []).insert(0, (datetime.now().strftime("%H:%M"), res.get("damage", "")))
        else:
            st.info("Your repair guide will appear here.")
        if st.session_state.get("history"):
            with st.expander("This session's diagnoses"):
                for t, d in st.session_state["history"][:10]:
                    st.write(f"{t} - {d}")


if __name__ == "__main__":
    main()
