# 📷 Smart Attendance System

A state-of-the-art, offline-first facial recognition attendance system featuring both a **Tkinter-based Desktop client** for real-time video capture and a **Flask-based Web dashboard** for administrative oversight.

Unlike standard applications that rely on simple image-processing heuristics, this project leverages a production-grade, deep-learning-based visual pipeline running locally on your device.

---

## 🔬 Core Facial Recognition Pipeline (Implemented Algorithms)

The application implements a robust, modular biometric pipeline for detection, feature extraction, and high-dimensional vector matching:

### 1. Face Detection
*   **MTCNN (Multi-task Cascaded Convolutional Networks):** The default face detection algorithm. MTCNN is a three-stage cascade structure (P-Net, R-Net, and O-Net) that uses deep convolutional neural networks to detect faces, filter bounding box proposals, and align faces.
*   **RetinaFace:** A state-of-the-art single-stage pixel-wise face localization framework. It utilizes a ResNet50 or MobileNet backbone to perform joint face detection, landmark localization (5 point facial landmarks), and 3D face reconstruction alignment (configured in `core/detector.py`).

### 2. Face Recognition (Feature Extraction)
*   **FaceNet (Inception-ResNet-v1):** Pretrained on datasets like **VGGFace2** and **CASIA-Webface**. It maps cropped facial images directly to a compact Euclidean space where distances correspond to facial similarity. It outputs a high-fidelity **512-dimensional normalized embedding vector** for every detected face.
*   **ArcFace:** Supported option utilizing Additive Angular Margin Loss to maximize class separability in feature spaces, ensuring robust recognition under varying angles.

### 3. Face Matching
*   **Cosine Similarity & Euclidean (L2) Distance Matcher:** A configurable distance computation module.
    *   **Cosine Metric:** Calculates similarity scores (`0.0` to `1.0`). Stricter thresholds (default `0.6` for FaceNet) ensure minimal false positives.
    *   **Euclidean Metric:** Compares raw spatial distances. Stricter thresholds (default `0.8` - `1.2`) are mapped dynamically.

---

## ⚡ Key Architecture & Features

1.  **Dual User Dashboards:**
    *   **Admin Dashboard:** Comprehensive profile oversight. Admins can register new student identities, manage teachers (CRUD operations), reset passwords, query globally aggregated logs, and download records as CSV files.
    *   **Teacher Dashboard:** Real-time webcam execution with real-time bounding box overlays, confidence score rendering, and instant automatic matching against student rosters.
2.  **Threaded Camera Stream (`ThreadedCamera`):** Captures frames from cameras in a separate background daemon thread to maintain UI responsiveness and prevent GUI lag.
3.  **Relational Database Backend:** Powered by SQLite with a clean SQLAlchemy ORM repository pattern. The system stores:
    *   Student metadata & active rosters.
    *   Hashed teacher login credentials.
    *   **512-dimensional floating-point array representations** of student facial signatures.
    *   Chronological attendance logs mapped to course sessions.
4.  **Standalone Distribution:** Includes build specifications (`SmartAttendance.spec`) for compiling the Python program into a native Windows executable (`.exe`) using PyInstaller, packing all deep learning weight architectures locally.

---

## 🛠️ Installation & Setup (For Developers)

### Prerequisites
*   Python 3.10 or higher
*   Microsoft Windows 10 / 11
*   An integrated or external USB Webcam

### 1. Setup Virtual Environment
Clone the repository, navigate to the folder, and create a virtual environment:
```bash
python -m venv venv
venv\Scripts\activate
```

### 2. Install Dependencies
Install all required machine learning and application framework libraries:
```bash
pip install -r requirements.txt
```

### 3. Seed Database
Initialize the schema and seed the SQLite database with mock student rosters, teachers, and attendance logs:
```bash
python seed.py
```
This generates the SQLite database at: `c:\Users\abhin\OneDrive\Desktop\face\data\database\attendance.db`.

---

## 🚀 Running the System

### Option A: Tkinter Desktop Client (Real-time Webcam Tracker)
Run the primary GUI client for webcam attendance tracking:
```bash
python run.py --desktop
```
*(Alternatively, run `python main.py` directly)*

### Option B: Flask Web Dashboard (Administrative Reporting)
Run the central management reporting system:
```bash
python run.py --web
```
Once initialized, open your browser and navigate to: **`http://127.0.0.1:5000`**

---

## 🔐 Default Seed Credentials

After database seeding, log in using the following roles:

| Role | Username | Password | Purpose |
| :--- | :--- | :--- | :--- |
| **Administrator** | `admin` | `admin123` | Complete user & roster management |
| **Teacher 1** | `teacher1` | `teacher123` | Start class attendance sessions |
| **Teacher 2** | `teacher2` | `teacher123` | Start class attendance sessions |
| **Viewer** | `viewer` | `viewer123` | General attendance logs viewing |

---

## 📂 Project Structure

```
├── core/                # Facial recognition algorithms & video thread management
│   ├── detector.py      # MTCNN & RetinaFace face detector factory
│   ├── recognizer.py    # FaceNet & ArcFace embedding generator factory
│   ├── matcher.py       # Cosine Similarity & Euclidean distance matcher
│   └── camera.py        # Multi-threaded non-blocking camera wrapper
├── database/            # Relational database models, repositories, and ORM setups
│   ├── models.py        # SQLAlchemy schema (Student, Embedding, Teacher, Logs)
│   ├── repositories.py  # Query implementations for students, teachers, & sessions
│   └── session.py       # SQLite connection manager and initializers
├── ui/                  # Tkinter Desktop application code
│   ├── screens/         # Admin and Teacher Dashboards
│   ├── components/      # Reusable Tkinter UI widgets
│   └── app.py           # Core Tkinter application loop
├── web/                 # Flask Web application code
│   ├── routes/          # Web views (Auth, API, Students, Teachers, Logs)
│   └── app.py           # Flask app factories and filters
├── run.py               # Unified entry point CLI (--desktop / --web)
└── seed.py              # Test database seeding utility
```
