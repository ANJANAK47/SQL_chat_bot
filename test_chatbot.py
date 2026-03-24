"""
Comprehensive Chatbot Test Suite
Tests various scenarios to ensure robustness
"""

import sys
import time

# Add project to path
sys.path.insert(0, '.')

from app.agent.workflow import run_agent
from app.agent.nodes import classify_question

# ============================================
# TEST CASES
# ============================================

# Format: (question, expected_type, description)
TEST_CASES = [
    # ========== GENERAL CHAT (Should NOT query database) ==========
    ("hi", "chat", "Simple greeting"),
    ("hello how are you", "chat", "Greeting with question"),
    ("what is Python?", "chat", "General knowledge question"),
    ("teach me machine learning", "chat", "Teaching request"),
    ("explain what is AI", "chat", "Explanation request"),
    ("can you help me learn programming?", "chat", "Learning request"),
    ("what's the weather like?", "chat", "Random question"),
    ("tell me a joke", "chat", "Entertainment request"),
    ("how does the internet work?", "chat", "Technical concept"),
    ("what is 2+2?", "chat", "Math question"),
    
    # ========== DATABASE QUERIES (Should query database) ==========
    ("how many students are there?", "database", "Count students"),
    ("show all students", "database", "List students"),
    ("list all courses", "database", "List courses"),
    ("who is Derek Rivera?", "database", "Specific student by name"),
    ("show student with id 30", "database", "Student by ID"),
    ("what are the grades of student 1?", "database", "Student grades"),
    ("show Computer Science students", "database", "Students by department"),
    ("list all instructors", "database", "List instructors"),
    ("how many courses are there?", "database", "Count courses"),
    ("show attendance records", "database", "Attendance query"),
    ("who are the Electronics students?", "database", "Department filter"),
    ("show enrollment details", "database", "Enrollment query"),
    ("what is the average grade?", "database", "Aggregate query"),
    ("find students in Mechanical department", "database", "Department search"),
    ("show me all the grades", "database", "All grades"),
    
    # ========== ANOMALY DETECTION ==========
    ("find failing students", "database", "Anomaly - failing"),
    ("who are the at-risk students?", "database", "Anomaly - at risk"),
    ("show students with poor attendance", "database", "Anomaly - attendance"),
    ("which students have low grades?", "database", "Anomaly - low grades"),
    
    # ========== EDGE CASES ==========
    ("student", "database", "Single keyword"),
    ("show", "chat", "Action word only - should be chat"),
    ("the student went to school", "chat", "Sentence with student word but not DB query"),
    ("I am a student of life", "chat", "Metaphorical use of student"),
    ("", "chat", "Empty question"),
]

def test_classification():
    """Test the question classification."""
    print("\n" + "="*60)
    print("TESTING QUESTION CLASSIFICATION")
    print("="*60)
    
    passed = 0
    failed = 0
    results = []
    
    for question, expected, description in TEST_CASES:
        if not question:
            continue
            
        try:
            result = classify_question(question)
            actual = result['type']
            status = "PASS" if actual == expected else "FAIL"
            
            if actual == expected:
                passed += 1
            else:
                failed += 1
                
            results.append({
                'question': question[:40],
                'expected': expected,
                'actual': actual,
                'status': status,
                'description': description
            })
            
        except Exception as e:
            failed += 1
            results.append({
                'question': question[:40],
                'expected': expected,
                'actual': f"ERROR: {str(e)[:30]}",
                'status': "ERROR",
                'description': description
            })
    
    # Print results
    print(f"\n{'Question':<42} {'Expected':<10} {'Actual':<10} {'Status'}")
    print("-" * 80)
    
    for r in results:
        print(f"{r['question']:<42} {r['expected']:<10} {r['actual']:<10} {r['status']}")
    
    print("-" * 80)
    print(f"TOTAL: {passed} passed, {failed} failed out of {passed + failed}")
    
    return passed, failed, results


def test_full_responses():
    """Test full agent responses for key scenarios."""
    print("\n" + "="*60)
    print("TESTING FULL AGENT RESPONSES")
    print("="*60)
    
    key_tests = [
        ("hi", "Should greet back"),
        ("how many students?", "Should return count"),
        ("who is Derek Rivera?", "Should find Derek Rivera"),
        ("show student id 30", "Should show Laura Turner"),
        ("what is Python?", "Should explain Python"),
        ("find failing students", "Should find anomalies"),
    ]
    
    results = []
    
    for question, expected_behavior in key_tests:
        print(f"\n>> Testing: '{question}'")
        print(f"   Expected: {expected_behavior}")
        
        try:
            start = time.time()
            result = run_agent(question)
            elapsed = time.time() - start
            
            response = result.get('response', 'No response')[:200]
            sql = result.get('sql_query', None)
            success = result.get('success', False)
            
            print(f"   Time: {elapsed:.2f}s")
            print(f"   Response: {response}...")
            if sql:
                print(f"   SQL: {sql[:80]}...")
            print(f"   Success: {success}")
            
            results.append({
                'question': question,
                'response': response,
                'sql': sql,
                'time': elapsed,
                'success': success
            })
            
        except Exception as e:
            print(f"   ERROR: {str(e)}")
            results.append({
                'question': question,
                'response': f"ERROR: {str(e)}",
                'sql': None,
                'time': 0,
                'success': False
            })
    
    return results


def main():
    print("\n" + "=== CHATBOT COMPREHENSIVE TEST SUITE ===".center(60))
    
    # Test 1: Classification
    passed, failed, class_results = test_classification()
    
    # Test 2: Full responses (only if classification mostly works)
    if passed > failed:
        response_results = test_full_responses()
    else:
        print("\n!! Skipping full response tests due to classification failures")
        response_results = []
    
    # Summary
    print("\n" + "="*60)
    print("SUMMARY")
    print("="*60)
    print(f"Classification: {passed}/{passed+failed} passed")
    
    if response_results:
        success_count = sum(1 for r in response_results if r['success'])
        print(f"Full Responses: {success_count}/{len(response_results)} successful")
        avg_time = sum(r['time'] for r in response_results) / len(response_results)
        print(f"Average Response Time: {avg_time:.2f}s")
    
    # List failures for fixing
    failures = [r for r in class_results if "FAIL" in r['status']]
    if failures:
        print("\nFAILURES TO FIX:")
        for f in failures:
            print(f"   - '{f['question']}' expected {f['expected']}, got {f['actual']}")


if __name__ == "__main__":
    main()

