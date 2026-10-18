import click
from app import create_app
from app.extensions import db

app = create_app()

@app.cli.command("setup")
@click.option("--email", default=None, help="Administrator email")
@click.option("--password", default=None, help="Administrator password")
def setup(email, password):
    """Create tables and an initial administrator."""
    from app.models import Admin, Profile, Setting
    db.create_all()
    email = email or app.config["ADMIN_EMAIL"]
    password = password or app.config["ADMIN_PASSWORD"]
    if not Admin.query.filter_by(email=email).first():
        db.session.add(Admin(email=email, name="Administrator"))
        admin = Admin.query.filter_by(email=email).first()
        admin.set_password(password)
    if not Profile.query.first():
        db.session.add(Profile(name="Your Name", title="Full Stack Developer",
                               bio="Tell the world about your work."))
    if not Setting.query.filter_by(key="site_title").first():
        db.session.add(Setting(key="site_title", value="My Portfolio"))
    db.session.commit()
    click.echo(f"Database ready. Administrator: {email}")

if __name__ == "__main__":
    app.run()

