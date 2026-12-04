# 🔧 RepairMate AI: Smart Household Repair Guidance

> Upload a photo of a broken item, describe the problem, and get **safe, step-by-step repair help** in seconds.

![Python](https://img.shields.io/badge/Python-3.10%2B-blue)
![Streamlit](https://img.shields.io/badge/Built%20with-Streamlit-ff4b4b)
![AI](https://img.shields.io/badge/AI-Gemini%20Vision-8e75b2)

---

## 📌 About the Project

Many people throw away household items or pay a technician for small problems because they do not understand what is wrong. A dripping tap or a loose door hinge is often a simple fix.

**RepairMate AI** helps with this problem. The user uploads a photo of the damaged item and writes a short description. The app then uses AI to:

1. Find the item and the visible damage
2. Explain the likely cause
3. Give easy, safe, step-by-step repair instructions
4. Tell the user to **call a professional** if the problem is dangerous

This is the **Streamlit version** of my project. It runs ML inference (photo + text → diagnosis) using the **Google Gemini Vision** model.

---

## ✨ Features

| Feature | What it does |
|---|---|
| 📷 **Photo upload or camera** | Upload an image (JPG, PNG, WEBP) or take a photo directly |
| 📝 **Problem description** | Write what is going wrong in your own words |
| 🗂️ **Item type selection** | Choose Plumbing, Electrical, Furniture, Walls, Doors/Windows or Appliances |
| 🤖 **AI diagnosis** | Gemini Vision looks at the photo and finds the likely fault |
| 📊 **Easy result cards** | Shows Severity, Difficulty and Confidence (%) |
| 🛠️ **Tools list** | Tells you which tools and parts you need |
| ✅ **Step-by-step checklist** | Repair steps you can tick off one by one |
| ⚠️ **Safety warnings** | Gas, electrical and structural problems always show a "call a professional" warning |
| 📴 **Offline mode** | Works without an API key using a built-in guide (text description only) |
| 🕘 **Session history** | Shows your recent diagnoses in the same session |

---

## 🛡️ Safety First

Safety is the most important part of this project. Some repairs can hurt people, so the app does **not** give repair steps for them.

The app checks the description for danger words (like *gas smell*, *sparks*, *burning smell*, *exposed wire*, *sagging ceiling*). If it finds them, it shows:

- 🔴 A red warning: **"Do not repair this yourself"**
- Only **immediate safety actions** (for example: switch off the main breaker, open windows, leave the area)
- Advice to call a gas supplier, licensed electrician or structural engineer

This safety check works **even if the AI gives a different answer**, so a user is never told to fix a dangerous fault alone.

---

## 🧰 Technologies Used

- **Python 3.10+**
- **Streamlit**: for the web app interface
- **Google Gemini Vision API** (`gemini-2.5-flash`): for image + text understanding
- **Pillow (PIL)**: for resizing and fixing the uploaded image
- **Requests**: for calling the Gemini API
- **Regex (re)**: for detecting dangerous keywords

---

## ⚙️ How It Works

```
  User uploads photo + writes description
                  │
                  ▼
     Image is resized and cleaned (Pillow)
                  │
                  ▼
   ┌──────────────────────────────┐
   │  Has Gemini API key?         │
   └──────────────────────────────┘
        │ Yes                │ No
        ▼                    ▼
  Gemini Vision        Offline guide
  analyses photo       (keyword matching)
  + text → JSON
        │                    │
        └─────────┬──────────┘
                  ▼
        Safety check (gas / electrical /
        structural keywords)
                  │
                  ▼
   Result shown: damage, severity, steps,
   tools, and professional-help warning
```

If Gemini fails for any reason (bad key, no internet), the app does not crash. It shows a message and switches to the offline guide.

---

## 📁 Project Structure

```
repairmate-streamlit/
│
├── app.py             # Main Streamlit app (all the code)
├── requirements.txt   # Python libraries needed
└── README.md          # This file
```

---

## 🚀 How to Run on Your Computer

**1. Clone the repository**

```bash
git clone https://github.com/<your-username>/<your-repo-name>.git
cd <your-repo-name>
```

**2. Install the libraries**

```bash
pip install -r requirements.txt
```

**3. Start the app**

```bash
streamlit run app.py
```

The app will open in your browser at `http://localhost:8501`.

---

## 🔑 Setting up the Gemini API Key

You can get a **free** key from [Google AI Studio](https://aistudio.google.com).

Use any **one** of these ways:

- **Easiest:** Paste the key in the **sidebar** of the app
- **Environment variable:**
  ```bash
  export GEMINI_API_KEY="your_key_here"
  ```
- **Streamlit secrets:** create the file `.streamlit/secrets.toml` and add:
  ```toml
  GEMINI_API_KEY = "your_key_here"
  ```

> ⚠️ **Never upload your real API key to GitHub.** Add `.streamlit/secrets.toml` to your `.gitignore` file.

**No key?** No problem. The app still works in **Offline mode**, but it can only read your text description, not the photo.

---

## 🧪 Example

**Input:**
- Photo of a kitchen tap
- Description: *"The tap drips all night even when fully closed."*

**Output:**
- **Problem:** Dripping tap
- **Severity:** Minor | **Difficulty:** Easy
- **Tools:** Spanner, screwdriver, replacement washer
- **Steps:** Close the isolation valve → Remove the handle → Replace the washer → Reassemble and test

**Dangerous input:** *"There is a burning smell from the socket and I see sparks."*
→ The app shows a **red warning** and tells the user to switch off the main breaker and call an electrician.

---

## ☁️ Free Deployment (Streamlit Community Cloud)

1. Push this project to your GitHub repository
2. Go to [share.streamlit.io](https://share.streamlit.io) and sign in with GitHub
3. Click **New app**, choose your repo, and select `app.py`
4. Open **Advanced settings → Secrets** and add:
   ```toml
   GEMINI_API_KEY = "your_key_here"
   ```
5. Click **Deploy**

---

## 🔮 Future Improvements

- Add more repair topics to the offline guide
- Support more languages
- Add video links for each repair step
- Use a small local model (like TensorFlow Lite) so photos can be checked without internet
- Save repair history for each user

---

## ⚠️ Disclaimer

RepairMate AI gives **general guidance only**. AI can make mistakes. For gas, electrical or structural problems, always call a qualified professional. The creator is not responsible for any damage or injury from following the steps.

---

## 👩‍💻 Author

**Your Name**
Course / Subject: *Emerging tools and applications*
College: *Sai Univeristy*
GitHub: [@yaswanthsaim](https://github.com/yaswanthsaim)

---

⭐ If you like this project, please give it a star on GitHub!
