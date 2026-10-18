def test_public_pages(client):
    assert client.get("/").status_code == 200
    assert client.get("/contact").status_code == 200
    assert client.get("/feedback").status_code == 200
    assert client.get("/robots.txt").status_code == 200
def test_admin_requires_login(client):
    assert client.get("/admin/").status_code == 302
def test_login_and_contact(client):
    assert client.post("/login", data={"email":"admin@example.com","password":"secret"}, follow_redirects=True).status_code == 200
    response=client.post("/contact", data={"name":"A User","email":"a@example.com","subject":"Hello","body":"This is a sufficiently long message."}, follow_redirects=True)
    assert response.status_code == 200
