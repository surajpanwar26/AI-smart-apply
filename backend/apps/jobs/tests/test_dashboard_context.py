from pathlib import Path
from unittest.mock import patch

from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase


class DashboardContextAPITests(APITestCase):
    """Integration tests for the dashboard context endpoint."""

    def setUp(self):
        User = get_user_model()
        self.user = User.objects.create_user(
            username="testuser",
            email="test@example.com",
            password="password123",
        )
        self.client.force_authenticate(self.user)
        self.endpoint = "/api/v1/jobs/dashboard/context/"

    @patch("apps.jobs.views.JobViewSet._get_job_recommendations")
    @patch("apps.jobs.views._find_master_resume_path")
    @patch("apps.jobs.views._load_profile_bundle")
    def test_dashboard_context_without_resume(self, mock_load_bundle, mock_find_resume, mock_get_jobs):
        mock_load_bundle.return_value = {
            "profile": {
                "first_name": "Ada",
                "last_name": "Lovelace",
                "city": "New York",
                "state": "NY",
                "country": "USA",
            },
            "personal_raw": {
                "phone_number": "123-456-7890",
                "current_city": "New York",
                "street": "123 Main St",
                "state": "NY",
                "zipcode": "10001",
                "country": "USA",
            },
            "settings": {
                "search_keywords": ["python", "ml", "ai"],
                "search_locations": ["Remote", "New York"],
                "max_daily_applications": 5,
                "auto_apply_threshold": 0.85,
            },
            "questions": {
                "linkedin_headline": "Senior Data Scientist",
                "linkedin_summary": "Experienced data scientist",
                "desired_salary": "150000",
                "notice_period": "2 weeks",
            },
            "config_dir": "C:/config",
        }
        mock_find_resume.return_value = None
        mock_get_jobs.return_value = []

        response = self.client.get(self.endpoint)

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        profile = payload["profile"]
        preferences = payload["preferences"]

        self.assertEqual(profile["first_name"], "Ada")
        self.assertEqual(profile["phone"], "123-456-7890")
        self.assertEqual(profile["address"], "123 Main St")
        self.assertEqual(preferences["search_keywords"], ["python", "ml", "ai"])
        self.assertEqual(preferences["search_locations"], ["Remote", "New York"])
        self.assertEqual(preferences["desired_salary"], "150000")
        self.assertIsNone(payload["master_resume"])
        self.assertEqual(payload["jobs"], [])

    @patch("apps.jobs.views.MasterResumeManager.serialize_master_resume")
    @patch("apps.jobs.views.MasterResumeManager.parse_master_resume")
    @patch("apps.jobs.views.JobViewSet._get_job_recommendations")
    @patch("apps.jobs.views._find_master_resume_path")
    @patch("apps.jobs.views._load_profile_bundle")
    def test_dashboard_context_with_resume(self, mock_load_bundle, mock_find_resume, mock_get_jobs, mock_parse_resume, mock_serialize_resume):
        mock_load_bundle.return_value = {
            "profile": {
                "first_name": "Grace",
                "last_name": "Hopper",
                "city": "Arlington",
                "state": "VA",
                "country": "USA",
            },
            "personal_raw": {
                "phone_number": "555-555-5555",
                "current_city": "Arlington",
                "street": "1 Navy Way",
                "state": "VA",
                "zipcode": "22202",
                "country": "USA",
            },
            "settings": {
                "search_keywords": ["python", "django", "rest", "async", "cloud", "extra"],
                "search_locations": ["Remote", "Washington, DC", "Arlington"],
                "max_daily_applications": 3,
                "auto_apply_threshold": 0.9,
            },
            "questions": {
                "linkedin_headline": "Principal Engineer",
                "linkedin_summary": "Built compilers and large-scale systems.",
                "desired_salary": "200000",
                "notice_period": "Immediate",
            },
            "config_dir": "C:/config",
        }
        mock_find_resume.return_value = Path("/fake/master_resume.docx")
        mock_parse_resume.return_value = object()
        mock_serialize_resume.return_value = {
            "skills": {
                "primary": [f"skill{i}" for i in range(15)],
                "secondary": ["leadership", "strategy", "innovation"],
            },
            "experience": [{"title": f"Role {i}"} for i in range(6)],
            "education": [{"degree": "MSc"} for _ in range(3)],
            "certifications": [{"name": f"Cert {i}"} for i in range(5)],
            "projects": [{"name": f"Project {i}"} for i in range(4)],
            "summary": "Seasoned technology leader",
        }
        mock_get_jobs.return_value = [
            {
                "id": "job-1",
                "title": "Staff Engineer",
                "company_name": "Innovative Labs",
            }
        ]

        response = self.client.get(self.endpoint)

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        resume_summary = payload["master_resume"]
        preferences = payload["preferences"]

        self.assertIsNotNone(resume_summary)
        self.assertLessEqual(len(resume_summary["experience"]), 3)
        self.assertLessEqual(len(resume_summary["education"]), 2)
        self.assertLessEqual(len(resume_summary["certifications"]), 4)
        self.assertLessEqual(len(resume_summary["projects"]), 3)
        for values in resume_summary["skills"].values():
            self.assertLessEqual(len(values), 12)

        self.assertEqual(preferences["search_keywords"], ["python", "django", "rest", "async", "cloud"])
        self.assertEqual(
            preferences["search_locations"],
            ["Remote", "Washington, DC", "Arlington"],
        )
        self.assertEqual(payload["jobs"], mock_get_jobs.return_value)
        mock_parse_resume.assert_called_once_with(str(Path("/fake/master_resume.docx")))
        mock_serialize_resume.assert_called_once()
        mock_get_jobs.assert_called_once_with(
            self.user,
            ["python", "django", "rest", "async", "cloud"],
            ["Remote", "Washington, DC", "Arlington"],
        )
