import zlib
import base64
import urllib.request

mermaid_code = """flowchart TD
    Admin["Admin"]
    Teacher["Teacher"]
    Student["Student (Physical)"]

    P1("1.0 Manage Users (Admin)")
    P2("2.0 Face Detection<br>(Haar Cascade)")
    P3("3.0 Face Recognition<br>(LBPH)")
    P4("4.0 Record Attendance")
    P5("5.0 Generate Reports (CSV)")

    DS1[("D1: Users Database")]
    DS2[("D2: Attendance Database")]

    Admin -- "Manage Teachers & Students" --> P1
    P1 -- "Store User Data" --> DS1

    Teacher -- "Initiate Webcam Session" --> P2
    Student -- "Live Video Feed" --> P2
    
    P2 -- "Cropped Face Image" --> P3
    DS1 -- "Fetch Enrolled LBPH Models" --> P3
    
    P3 -- "Recognized Student ID" --> P4
    P4 -- "Mark as Present" --> DS2
    
    Admin -- "Specify Date Filter" --> P5
    Teacher -- "Specify Date Filter" --> P5
    
    DS2 -- "Retrieve Attendance Records" --> P5
    P5 -- "Export CSV Report" --> Admin
    P5 -- "Export CSV Report" --> Teacher
"""

compressed = zlib.compress(mermaid_code.encode('utf-8'))
b64 = base64.urlsafe_b64encode(compressed).decode('utf-8')
url = "https://kroki.io/mermaid/png/" + b64

output_path = r"c:\Users\abhin\OneDrive\Desktop\face\DFD.png"
print(f"Downloading DFD image from Kroki to {output_path}...")
try:
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    with urllib.request.urlopen(req) as response, open(output_path, 'wb') as out_file:
        out_file.write(response.read())
    print("Download successful! Saved as DFD.png")
except Exception as e:
    print(f"Error downloading image: {e}")
