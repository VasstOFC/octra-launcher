import os
import tempfile
import unittest

_tmp = tempfile.mkdtemp()
os.environ["DATA_DIR"] = _tmp
os.environ["DATABASE_PATH"] = os.path.join(_tmp, "test.db")
os.environ["JWT_SECRET"] = "test-secret-" + "x" * 40
os.environ.pop("API_KEY", None)

from fastapi.testclient import TestClient  # noqa: E402

from octra_api.auth_util import offline_player_uuid  # noqa: E402
from octra_api.main import app  # noqa: E402

PNG = b"\x89PNG\r\n\x1a\n" + b"0" * 32
client = TestClient(app)


def register(nick, uuid=None, account_type="offline"):
	return client.post(
		"/api/v1/auth/register",
		json={
			"password": "haslo1234",
			"minecraft_nick": nick,
			"profile_uuid": uuid or offline_player_uuid(nick),
			"account_type": account_type,
		},
	)


def put(uuid, token, name):
	return client.put(
		f"/skins/{uuid}",
		content=PNG,
		headers={"Authorization": f"Bearer {token}", "X-Lumen-Name": name},
	)


class SkinAuthTest(unittest.TestCase):
	@classmethod
	def setUpClass(cls):
		cls.alice = register("Alice").json()["token"]
		cls.bob = register("Bob").json()["token"]
		cls.premium_uuid = "11111111-2222-4333-8444-555555555555"
		cls.carol = register("Carol", cls.premium_uuid, "premium").json()["token"]

	def test_own_skin(self):
		self.assertEqual(put(offline_player_uuid("Alice"), self.alice, "Alice").status_code, 200)

	def test_premium_own_uuids(self):
		self.assertEqual(put(self.premium_uuid, self.carol, "Carol").status_code, 200)
		self.assertEqual(put(offline_player_uuid("Carol"), self.carol, "Carol").status_code, 200)

	def test_cannot_overwrite_other_user(self):
		self.assertEqual(put(offline_player_uuid("Alice"), self.bob, "Bob").status_code, 401)
		self.assertEqual(put(self.premium_uuid, self.bob, "Bob").status_code, 401)

	def test_cannot_claim_foreign_offline_uuid(self):
		self.assertEqual(register("Mallory", offline_player_uuid("Dave")).status_code, 400)
		self.assertEqual(register("Eve", offline_player_uuid("Dave"), "premium").status_code, 400)

	def test_no_token(self):
		r = client.put(f"/skins/{offline_player_uuid('Alice')}", content=PNG)
		self.assertEqual(r.status_code, 401)


if __name__ == "__main__":
	unittest.main()
