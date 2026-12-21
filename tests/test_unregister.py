from copy import deepcopy
from unittest import TestCase

from fastapi.testclient import TestClient

from src.app import activities, app


class UnregisterTests(TestCase):
    def setUp(self):
        self.original_activities = deepcopy(activities)
        self.client = TestClient(app)
        self.addCleanup(self.client.close)
        self.addCleanup(self.restore_activities)

    def restore_activities(self):
        activities.clear()
        activities.update(self.original_activities)

    def test_unregister_removes_only_selected_participant(self):
        email = activities["Chess Club"]["participants"][0]
        response = self.client.delete(
            "/activities/Chess%20Club/unregister", params={"email": email}
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json(), {"message": f"Unregistered {email} from Chess Club"}
        )
        expected = deepcopy(self.original_activities)
        expected["Chess Club"]["participants"].remove(email)
        self.assertEqual(self.client.get("/activities").json(), expected)

        repeated = self.client.delete(
            "/activities/Chess%20Club/unregister", params={"email": email}
        )
        self.assertEqual(repeated.status_code, 404)
        self.assertEqual(activities, expected)

    def test_unregister_unknown_activity_or_participant_leaves_data_unchanged(self):
        for activity, email, detail in [
            ("Unknown", "michael@mergington.edu", "Activity not found"),
            ("Chess Club", "missing@mergington.edu", "Student is not signed up"),
        ]:
            with self.subTest(activity=activity, email=email):
                response = self.client.delete(
                    f"/activities/{activity}/unregister", params={"email": email}
                )
                self.assertEqual(response.status_code, 404)
                self.assertEqual(response.json(), {"detail": detail})
                self.assertEqual(activities, self.original_activities)

    def test_unregister_last_participant_leaves_activity_available(self):
        for email in self.original_activities["Chess Club"]["participants"]:
            response = self.client.delete(
                "/activities/Chess%20Club/unregister", params={"email": email}
            )
            self.assertEqual(response.status_code, 200)

        activity = self.client.get("/activities").json()["Chess Club"]
        self.assertEqual(activity["participants"], [])
        self.assertEqual(
            activity["max_participants"],
            self.original_activities["Chess Club"]["max_participants"],
        )
