# Data Flow Diagram (DFD) - Smart Attendance System

Below is the **Level 1 Data Flow Diagram (DFD)** illustrating the attendance tracking process using the designated desktop application. The system relies on **MTCNN / RetinaFace** for face detection and **FaceNet / ArcFace** for face recognition and high-dimensional embedding extraction, followed by a distance metric matching logic (Cosine / Euclidean).

```mermaid
flowchart TD
    %% External Entities (Actors)
    Admin["Admin"]
    Teacher["Teacher"]
    Student["Student (Physical)"]

    %% Processes
    P1("1.0 Manage Users & Rosters (Admin)")
    P2("2.0 Face Detection<br/>(Algorithm: MTCNN / RetinaFace)")
    P3("3.0 Face Embedding Generation<br/>(Model: FaceNet / ArcFace)")
    P4("4.0 Match Encodings & Mark Attendance<br/>(Metric: Cosine Similarity / Euclidean Distance)")
    P5("5.0 Generate Reports (CSV)")

    %% Data Stores
    DS1[("D1: Users & Student Embeddings Database")]
    DS2[("D2: Attendance Logs Database")]

    %% Administrative Data Flows
    Admin -- "Register Students & Teachers" --> P1
    P1 -- "Store User Details & Embeddings" --> DS1

    %% Attendance Capture Data Flows
    Teacher -- "Initiate Webcam Session" --> P2
    Student -- "Live Video Feed" --> P2
    
    P2 -- "Cropped & Aligned Face Frame" --> P3
    P3 -- "Generate 512-dim Embedding Vector" --> P4
    DS1 -- "Fetch Enrolled Student Embeddings" --> P4
    
    P4 -- "Recognized Student ID & Confidence" --> P5
    P5 -- "Mark Present / Log Attendance" --> DS2
    
    %% Report Download Data Flows
    Admin -- "Specify Date / Class Filter" --> P5
    Teacher -- "Specify Date / Class Filter" --> P5
    
    DS2 -- "Retrieve Attendance Logs" --> P5
    P5 -- "Export CSV Report" --> Admin
    P5 -- "Export CSV Report" --> Teacher
```

## Description of Processes

1. **Manage Users & Rosters (Admin):** The Administrator registers/edits teacher and student profile information which is stored in the **Users & Student Embeddings Database** (D1), including student profiles and associated face embedding signatures.
2. **Face Detection (MTCNN / RetinaFace):** When a teacher initiates an attendance session, the webcam actively captures a live video feed of the students. The **MTCNN** or **RetinaFace** algorithm isolates face bounding boxes and key facial landmarks.
3. **Face Embedding Generation (FaceNet / ArcFace):** The cropped face frames are resized and preprocessed, then fed into **FaceNet** or **ArcFace** to extract a 512-dimensional normalized float embedding vector mapping the unique facial architecture.
4. **Match Encodings & Mark Attendance (FaceMatcher):** The generated query vector is matched against enrolled embeddings retrieved from the database (D1). If the best match meets the configurable threshold (e.g., Cosine Similarity $\ge 0.6$ or Euclidean distance $\le 0.8$), the student is identified.
5. **Generate Reports (CSV):** The system records successful matches in the **Attendance Logs Database** (D2). Both Admins and Teachers can request logs filtered by date or subject and export them as CSV reports.
