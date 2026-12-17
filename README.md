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
![Choreo IAM](https://img.shields.io/badge/Auth-Choreo%20IAM-FF7300)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-Neon%20Cloud-4169E1?logo=postgresql&logoColor=white)
![Neon](https://img.shields.io/badge/Neon-Serverless%20Postgres-00E599)

</div>

<!-- Add your screenshots to docs/screenshots/ and update the file names below -->

<div align="center">
  <img src="docs/screenshots/HomeSignIn.png" width="420" />
</div>

<br>

<div align="center">
  <img src="docs/screenshots/ChoreoIAMLogin.png" width="420" />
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

### 1. Configure Choreo IAM and the local database

Follow the [login-only setup guide](docs/choreo-iam.md) to configure the Development application, initialize an empty PostgreSQL test database and manually approve a teacher. The Flask app requires a separate `MOCHI_TEST_DATABASE_URL`. The previous shared Neon setup alone will no longer start the application.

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