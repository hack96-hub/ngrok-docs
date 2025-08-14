import requests
import sys
import json
import time
from datetime import datetime

class CodeGenAPITester:
    def __init__(self, base_url="https://appfromtext.preview.emergentagent.com"):
        self.base_url = base_url
        self.tests_run = 0
        self.tests_passed = 0
        self.project_id = None

    def run_test(self, name, method, endpoint, expected_status, data=None, response_type='json'):
        """Run a single API test"""
        url = f"{self.base_url}/{endpoint}"
        headers = {'Content-Type': 'application/json'}

        self.tests_run += 1
        print(f"\n🔍 Testing {name}...")
        print(f"   URL: {url}")
        
        try:
            if method == 'GET':
                response = requests.get(url, headers=headers, timeout=30)
            elif method == 'POST':
                if response_type == 'blob':
                    response = requests.post(url, json=data, headers=headers, timeout=30)
                else:
                    response = requests.post(url, json=data, headers=headers, timeout=30)

            print(f"   Status Code: {response.status_code}")
            
            success = response.status_code == expected_status
            if success:
                self.tests_passed += 1
                print(f"✅ Passed - Status: {response.status_code}")
                
                if response_type == 'json' and response.content:
                    try:
                        response_data = response.json()
                        print(f"   Response keys: {list(response_data.keys()) if isinstance(response_data, dict) else 'Not a dict'}")
                        return True, response_data
                    except json.JSONDecodeError:
                        print(f"   Response text: {response.text[:200]}...")
                        return True, response.text
                elif response_type == 'blob':
                    print(f"   Response size: {len(response.content)} bytes")
                    return True, response.content
                else:
                    return True, response.text
            else:
                print(f"❌ Failed - Expected {expected_status}, got {response.status_code}")
                print(f"   Response: {response.text[:200]}...")
                return False, {}

        except requests.exceptions.Timeout:
            print(f"❌ Failed - Request timeout (30s)")
            return False, {}
        except Exception as e:
            print(f"❌ Failed - Error: {str(e)}")
            return False, {}

    def test_health_check(self):
        """Test health check endpoint"""
        success, response = self.run_test(
            "Health Check",
            "GET",
            "api/health",
            200
        )
        return success

    def test_generate_code(self, prompt="Une calculatrice simple"):
        """Test code generation endpoint"""
        success, response = self.run_test(
            "Generate Code",
            "POST",
            "api/generate-code",
            200,
            data={
                "prompt": prompt,
                "project_name": f"Test Project {datetime.now().strftime('%H%M%S')}"
            }
        )
        
        if success and isinstance(response, dict):
            if 'project' in response and 'id' in response['project']:
                self.project_id = response['project']['id']
                print(f"   Generated project ID: {self.project_id}")
                
                # Check if generated code has required fields
                if 'generated_code' in response:
                    code = response['generated_code']
                    required_fields = ['html', 'css', 'javascript']
                    missing_fields = [field for field in required_fields if field not in code]
                    if missing_fields:
                        print(f"   ⚠️  Missing code fields: {missing_fields}")
                    else:
                        print(f"   ✅ All code fields present: {required_fields}")
                        print(f"   HTML length: {len(code.get('html', ''))} chars")
                        print(f"   CSS length: {len(code.get('css', ''))} chars")
                        print(f"   JS length: {len(code.get('javascript', ''))} chars")
                
        return success

    def test_get_projects(self):
        """Test get all projects endpoint"""
        success, response = self.run_test(
            "Get Projects",
            "GET",
            "api/projects",
            200
        )
        
        if success and isinstance(response, dict):
            projects = response.get('projects', [])
            print(f"   Found {len(projects)} projects")
            if projects:
                print(f"   Latest project: {projects[0].get('name', 'Unknown')}")
        
        return success

    def test_get_specific_project(self):
        """Test get specific project endpoint"""
        if not self.project_id:
            print("❌ Skipping - No project ID available")
            return False
            
        success, response = self.run_test(
            "Get Specific Project",
            "GET",
            f"api/projects/{self.project_id}",
            200
        )
        
        if success and isinstance(response, dict):
            project = response.get('project', {})
            print(f"   Project name: {project.get('name', 'Unknown')}")
            print(f"   Project prompt: {project.get('prompt', 'Unknown')[:50]}...")
        
        return success

    def test_download_project(self):
        """Test download project endpoint"""
        if not self.project_id:
            print("❌ Skipping - No project ID available")
            return False
            
        success, response = self.run_test(
            "Download Project",
            "POST",
            f"api/projects/{self.project_id}/download",
            200,
            data={},
            response_type='blob'
        )
        
        if success:
            print(f"   ZIP file size: {len(response)} bytes")
            # Basic validation that it's a ZIP file
            if response[:2] == b'PK':
                print("   ✅ Valid ZIP file signature")
            else:
                print("   ⚠️  Invalid ZIP file signature")
        
        return success

def main():
    print("🚀 Starting CodeGen API Tests")
    print("=" * 50)
    
    # Setup
    tester = CodeGenAPITester()
    
    # Run tests in sequence
    print("\n📋 Running Backend API Tests...")
    
    # 1. Health check
    if not tester.test_health_check():
        print("❌ Health check failed - API may be down")
        return 1
    
    # 2. Generate code (this may take time due to AI processing)
    print("\n⏳ Testing code generation (this may take 10-30 seconds)...")
    if not tester.test_generate_code("Une application de todo list avec animations"):
        print("❌ Code generation failed")
        return 1
    
    # Wait a bit for database to be consistent
    time.sleep(2)
    
    # 3. Get all projects
    if not tester.test_get_projects():
        print("❌ Get projects failed")
        return 1
    
    # 4. Get specific project
    if not tester.test_get_specific_project():
        print("❌ Get specific project failed")
        return 1
    
    # 5. Download project
    if not tester.test_download_project():
        print("❌ Download project failed")
        return 1
    
    # Print final results
    print("\n" + "=" * 50)
    print(f"📊 Final Results: {tester.tests_passed}/{tester.tests_run} tests passed")
    
    if tester.tests_passed == tester.tests_run:
        print("🎉 All backend tests passed!")
        return 0
    else:
        print(f"❌ {tester.tests_run - tester.tests_passed} tests failed")
        return 1

if __name__ == "__main__":
    sys.exit(main())