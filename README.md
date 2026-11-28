<div align="center">

<img src="src/assets/mochi-mascot.jpeg" alt="Mochi the mascot" width="140" />

# Mochi - Virtual Teaching Assistant

**An AI-powered virtual teaching assistant for preschool teachers and classrooms**

![React](https://img.shields.io/badge/React-TypeScript-61DAFB?logo=react&logoColor=black)
![TypeScript](https://img.shields.io/badge/TypeScript-5-3178C6?logo=typescript&logoColor=white)
![Python](https://img.shields.io/badge/Python-Flask-3776AB?logo=python&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-REST%20API-000000?logo=flask&logoColor=white)
![Tailwind CSS](https://img.shields.io/badge/Tailwind%20CSS-UI-06B6D4?logo=tailwindcss&logoColor=white)
![Google Gemini](https://img.shields.io/badge/AI-Google%20Gemini-8E75B2?logo=googlegemini&logoColor=white)
![WSO2 Asgardeo](https://img.shields.io/badge/Auth-WSO2%20Asgardeo-FF7300)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-Neon%20Cloud-4169E1?logo=postgresql&logoColor=white)
![Neon](https://img.shields.io/badge/Neon-Serverless%20Postgres-00E599)

</div>

<!-- Add your screenshots to docs/screenshots/ and update the file names below -->
<div align="center">
  <img src="docs/screenshots/AsgardeoLogin.png" width="420" />
  <img src="docs/screenshots/Dashboard.png" width="420" />
</div>

<br>

<div align="center">
  <img src="docs/screenshots/TalktoMochi.png" width="420" />
  <img src="docs/screenshots/PhoenticDashboard.png" width="420" />
</div>

<br>

<div align="center">
  <img src="docs/screenshots/HealthData.png" width="420" />
  <img src="docs/screenshots/Activity.png" width="420" />
</div>

<br>

---

👥 The Team
This project was developed by:

Namitha Danupama - [\[GitHub Link\]](https://github.com/NamithaDanupama)

Thewan Jayaweera  - [\[GitHub Link\]](https://github.com/Thewjay)

Sandes Damunugalla- [\[GitHub Link\]](https://github.com/Sandes-Damunu)

Movindu Gamage  - [\[GitHub Link\]](https://github.com/Movindu-Gamage)

Hesandu Disanayaka - [\[GitHub Link\]](https://github.com/Hesanduu)

Punsith Wikramanayaka - [\[GitHub Link\]](https://github.com/PunsithR)

## Project Setup Instructions

If you've been given access to this repository and the `.env` file, please follow these steps to get both the frontend and backend running locally.

### 1. Environment Variables
Before running the application, place the provided `.env` file in the root directory (or inside the `backend/` folder, depending on the agreed-upon configuration).

### 2. Frontend Setup (React/Vite)
You need [Node.js](https://nodejs.org/) installed on your computer.

Open a terminal in the root project folder and run:
```bash
# Install all required React packages
npm install

# Start the frontend development server
npm run dev
```

### 3. Backend Setup (Python/Flask)
You need [Python](https://www.python.org/downloads/) installed on your computer.

Open a **new** terminal window, navigate to the `backend` folder, and run:
```bash
# Navigate to the backend directory
cd backend

# Create a virtual environment (Recommended)
python -m venv venv

# Activate the virtual environment
# On Windows:
venv\Scripts\activate
# On Mac/Linux:
source venv/bin/activate

# Install all required Python packages
pip install -r requirements.txt

# Start the Flask backend server
python app.py
```