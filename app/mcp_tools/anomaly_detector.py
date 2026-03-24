"""
Anomaly Detector Tool.
Uses Isolation Forest to find unusual patterns in student data.
"""

import pandas as pd
import numpy as np
from sklearn.ensemble import IsolationForest
from typing import Dict, Any, List
from app.config import ANOMALY_CONTAMINATION
from app.database import execute_query


class AnomalyDetector:
    
    def __init__(self):
        self.contamination = ANOMALY_CONTAMINATION

    def detect_grade_anomalies(self) -> Dict[str, Any]:
        try:
            query = """
            SELECT
                s.student_id,
                s.name,
                s.department,
                AVG(g.marks) as avg_marks,
                MIN(g.marks) as min_marks,
                MAX(g.marks) as max_marks,
                MAX(g.marks) - MIN(g.marks) as grade_range,
                COUNT(g.grade_id) as total_exams
            FROM students s
            JOIN grades g ON s.student_id = g.student_id
            GROUP BY s.student_id, s.name, s.department
            HAVING total_exams >= 2
            """

            results = execute_query(query)

            if not results:
                return {"success": False, "error": "No grade found", "anomalies": []}

            df = pd.DataFrame(results)
            features = df[['avg_marks', 'min_marks', 'grade_range']].values

            model = IsolationForest(contamination=self.contamination, random_state=42)
            df['anomaly_score'] = model.fit_predict(features)
            df['is_anomaly'] = df['anomaly_score'] == -1

            anomalies = df[df['is_anomaly']].to_dict('records')
            return {
                "success": True,
                "type": "grade_anomalies",
                "anomalies": anomalies,
                "total_students": len(df),
                "anomaly_count": len(anomalies),
                "error": None
            }
        except Exception as e:
            return {"success": False, "error": str(e), "anomalies": []}

    def detect_attendance_anomalies(self) -> Dict[str, Any]:
        try:
            query = """
            SELECT
                s.student_id,
                s.name,
                s.department,
                COUNT(CASE WHEN a.status = 'present' THEN 1 END) as present_count,
                COUNT(CASE WHEN a.status = 'absent' THEN 1 END) as absent_count,
                COUNT(CASE WHEN a.status = 'late' THEN 1 END) as late_count,
                COUNT(a.attendance_id) as total_classes,
                ROUND(COUNT(CASE WHEN a.status = 'absent' THEN 1 END) * 100.0 / COUNT(a.attendance_id), 2) as absence_rate
            FROM students s
            JOIN attendance a ON s.student_id = a.student_id
            GROUP BY s.student_id, s.name, s.department
            HAVING total_classes >= 3
            """
            results = execute_query(query)
            
            if not results:
                return {"success": False, "error": "No attendance data found", "anomalies": []}

            df = pd.DataFrame(results)
            features = df[['absent_count', 'absence_rate']].values
            
            model = IsolationForest(contamination=self.contamination, random_state=42)
            df['anomaly_score'] = model.fit_predict(features)
            df['is_anomaly'] = df['anomaly_score'] == -1
            
            anomalies = df[df['is_anomaly']].to_dict('records')
            return {
                "success": True,
                "type": "attendance_anomalies",
                "anomalies": anomalies,
                "total_students": len(df),
                "anomaly_count": len(anomalies),
                "error": None
            }
        except Exception as e:
            return {"success": False, "error": str(e), "anomalies": []}

    def detect_combined_anomalies(self) -> Dict[str, Any]:
        try:
            query = """
            SELECT
                s.student_id,
                s.name,
                s.department,
                AVG(g.marks) as avg_marks,
                MIN(g.marks) as min_marks,
                MAX(g.marks) - MIN(g.marks) as grade_drop,
                COUNT(DISTINCT CASE WHEN a.status = 'absent' THEN a.attendance_id END) as absences
            FROM students s
            LEFT JOIN grades g ON s.student_id = g.student_id
            LEFT JOIN attendance a ON s.student_id = a.student_id
            GROUP BY s.student_id, s.name, s.department
            HAVING avg_marks IS NOT NULL
            """
            results = execute_query(query)
            
            if not results:
                return {"success": False, "error": "No data found", "anomalies": []}
            
            df = pd.DataFrame(results)
            df = df.fillna(0)
            features = df[['avg_marks', 'grade_drop', 'absences']].values
            
            model = IsolationForest(contamination=self.contamination, random_state=42)
            df['anomaly_score'] = model.fit_predict(features)
            df['is_anomaly'] = df['anomaly_score'] == -1

            anomalies = df[df['is_anomaly']].to_dict('records')
            return {
                "success": True,
                "type": "combined_anomalies",
                "anomalies": anomalies,
                "total_students": len(df),
                "anomaly_count": len(anomalies),
                "error": None
            }
        except Exception as e:
            return {"success": False, "error": str(e), "anomalies": []}

    def get_student_risk_report(self, student_id: int) -> Dict[str, Any]:
        try:
            student_query = f"SELECT * FROM students WHERE student_id = {student_id}"
            student = execute_query(student_query)
            
            if not student:
                return {"success": False, "error": "Student not found"}

            grade_query = f"""
            SELECT c.course_name, g.marks, g.grade_letter, g.exam_type, g.exam_date
            FROM grades g
            JOIN courses c ON g.course_id = c.course_id
            WHERE g.student_id = {student_id}
            ORDER BY g.exam_date
            """
            grades = execute_query(grade_query)

            attendance_query = f"""
            SELECT c.course_name, a.attendance_date, a.status
            FROM attendance a
            JOIN courses c ON a.course_id = c.course_id
            WHERE a.student_id = {student_id}
            ORDER BY a.attendance_date
            """
            attendance = execute_query(attendance_query)

            avg_marks = sum(g['marks'] for g in grades) / len(grades) if grades else 0
            absences = sum(1 for a in attendance if a['status'] == 'absent')
            total_classes = len(attendance)
            absence_rate = (absences / total_classes * 100) if total_classes > 0 else 0
            
            risk_level = "LOW"
            if avg_marks < 50 or absence_rate > 50:
                risk_level = "HIGH"
            elif avg_marks < 60 or absence_rate > 30:
                risk_level = "MEDIUM"
            
            return {
                "success": True,
                "student": student[0],
                "grades": grades,
                "attendance": attendance,
                "summary": {
                    "avg_marks": round(avg_marks, 2),
                    "total_exams": len(grades),
                    "absences": absences,
                    "total_classes": total_classes,
                    "absence_rate": round(absence_rate, 2),
                    "risk_level": risk_level
                }
            }
            
        except Exception as e:
            return {"success": False, "error": str(e)}


# ============================================
# SINGLETON INSTANCE
# ============================================
_anomaly_detector_instance = None

def get_anomaly_detector() -> AnomalyDetector:
    global _anomaly_detector_instance
    if _anomaly_detector_instance is None:
        _anomaly_detector_instance = AnomalyDetector()
    return _anomaly_detector_instance


# ============================================
# TEST
# ============================================
if __name__ == "__main__":
    print("Testing Anomaly Detector...\n")
    
    detector = get_anomaly_detector()
    
    # Test 1: Grade anomalies
    print("=" * 50)
    print("Test 1: Detecting Grade Anomalies")
    print("=" * 50)
    result = detector.detect_grade_anomalies()
    print(f"Success: {result['success']}")
    print(f"Total students analyzed: {result.get('total_students', 0)}")
    print(f"Anomalies found: {result.get('anomaly_count', 0)}")
    if result.get('anomalies'):
        print("\nStudents with unusual grades:")
        for a in result['anomalies']:
            print(f"  - {a['name']}: avg={a['avg_marks']:.1f}, min={a['min_marks']:.1f}")
    
    # Test 2: Attendance anomalies
    print("\n" + "=" * 50)
    print("Test 2: Detecting Attendance Anomalies")
    print("=" * 50)
    result = detector.detect_attendance_anomalies()
    print(f"Success: {result['success']}")
    print(f"Anomalies found: {result.get('anomaly_count', 0)}")
    if result.get('anomalies'):
        print("\nStudents with unusual attendance:")
        for a in result['anomalies']:
            print(f"  - {a['name']}: absences={a['absent_count']}, rate={a['absence_rate']}%")
    
    # Test 3: Combined anomalies
    print("\n" + "=" * 50)
    print("Test 3: Detecting Combined Anomalies")
    print("=" * 50)
    result = detector.detect_combined_anomalies()
    print(f"Success: {result['success']}")
    print(f"Anomalies found: {result.get('anomaly_count', 0)}")
    if result.get('anomalies'):
        print("\nAt-risk students:")
        for a in result['anomalies']:
            print(f"  - {a['name']}: avg={a['avg_marks']:.1f}, absences={a['absences']}")
