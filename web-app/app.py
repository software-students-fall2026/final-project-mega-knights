import os
from datetime import date
from bson import ObjectId
from flask import Flask, abort, redirect, render_template, request
from db import (
    add_chore,
    add_roommate,
    create_household,
    get_db,
    get_household,
    get_schedule,
    list_chores,
    list_roommates,
    save_schedule,
)
from services import ServiceError, call_calendar, call_rotation

DAYS = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]
DAY_NAMES = dict(zip(DAYS, [
    "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday",
]))

def create_app(db=None):
    app = Flask(__name__)
    app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "dev")
    # tests pass in a fake db, otherwise use the real one
    if db is None:
        db = get_db()
    app.config["DB"] = db

    @app.route("/")
    def home():
        return render_template("index.html")

    @app.route("/households", methods=["POST"])
    def make_household():
        name = request.form.get("name", "").strip()
        # no name, send them back to the home page
        if name == "":
            return redirect("/")
        household = create_household(app.config["DB"], name)
        return redirect("/h/" + household["slug"])
    
    @app.route("/h/<slug>")
    def household_page(slug):
        household = get_household(app.config["DB"], slug)
        # no household with that code
        if household is None:
            abort(404)
        roommates = list_roommates(app.config["DB"], household["_id"])
        chores = list_chores(app.config["DB"], household["_id"])
        return render_template(
            "household.html",
            household=household,
            roommates=roommates,
            chores=chores,
            days=DAYS,
        )

    @app.route("/h/<slug>/roommates", methods=["POST"])
    @app.route("/h/<slug>/roommates/<roommate_id>/edit", methods=["POST"])
    def new_roommate(slug, roommate_id=None):
        db = app.config["DB"]
        household = get_household(db, slug)
        if household is None:
            abort(404)

        name = request.form.get("name", "").strip()
        # no name, just go back to the household page
        if name == "":
            if roommate_id is not None:
                abort(400, "Enter a roommate name.")
            return redirect("/h/" + slug)
        picked = request.form.getlist("free_days")
        free_days = [day for day in DAYS if day in picked]
        # not allowed to pick no days (don't be a slacker. note this would be fun to demo)
        if free_days == []:
            roommates = list_roommates(app.config["DB"], household["_id"])
            chores = list_chores(app.config["DB"], household["_id"])
            return render_template(
                "household.html",
                household=household,
                roommates=roommates,
                chores=chores,
                days=DAYS,
                error="Pick at least one day you're free.",
            ), 400

        if roommate_id is None:
            add_roommate(db, household["_id"], name, free_days)
        else:
            if not ObjectId.is_valid(roommate_id):
                abort(404)
            result = db.roommates.update_one(
                {"_id": ObjectId(roommate_id), "household_id": household["_id"]},
                {"$set": {"name": name, "free_days": free_days}},
            )
            if not result.matched_count:
                abort(404)
        return redirect("/h/" + slug)

    @app.route("/h/<slug>/chores", methods=["POST"])
    @app.route("/h/<slug>/chores/<chore_id>/edit", methods=["POST"])
    def new_chore(slug, chore_id=None):
        db = app.config["DB"]
        household = get_household(db, slug)
        if household is None:
            abort(404)

        name = request.form.get("name", "").strip()
        start_date = request.form.get("start_date", "").strip()
        end_date = request.form.get("end_date", "").strip()

        try:
            times_per_week = int(request.form.get("times_per_week", ""))
        except (TypeError, ValueError):
            times_per_week = None

        valid_dates = True
        if start_date and end_date:
            try:
                valid_dates = date.fromisoformat(end_date) >= date.fromisoformat(start_date)
            except ValueError:
                valid_dates = False

        if (
            name == ""
            or start_date == ""
            or end_date == ""
            or times_per_week not in range(1, 8)
            or not valid_dates
        ):
            roommates = list_roommates(app.config["DB"], household["_id"])
            chores = list_chores(app.config["DB"], household["_id"])
            return render_template(
                "household.html",
                household=household,
                roommates=roommates,
                chores=chores,
                days=DAYS,
                error="Enter a chore name, 1-7 times per week, and valid dates.",
            ), 400

        if chore_id is None:
            add_chore(db, household["_id"], name, times_per_week, start_date, end_date)
        else:
            if not ObjectId.is_valid(chore_id):
                abort(404)
            result = db.chores.update_one(
                {"_id": ObjectId(chore_id), "household_id": household["_id"]},
                {"$set": {
                    "name": name,
                    "times_per_week": times_per_week,
                    "start_date": start_date,
                    "end_date": end_date,
                }},
            )
            if not result.matched_count:
                abort(404)
        return redirect("/h/" + slug)
    
    @app.route(
        "/h/<slug>/<any(roommates, chores):collection>/<item_id>/delete",
        methods=["POST"],
    )
    def delete_item(slug, collection, item_id):
        db = app.config["DB"]
        household = get_household(db, slug)
        if household is None or not ObjectId.is_valid(item_id):
            abort(404)

        household_filter = {"household_id": household["_id"]}
        result = db[collection].delete_one(
            {"_id": ObjectId(item_id), **household_filter}
        )
        if not result.deleted_count:
            abort(404)
        if db[collection].find_one(household_filter) is None:
            db.schedules.delete_one(household_filter)
        return redirect("/h/" + slug)

    @app.route("/join")
    def join():
        # codes are lowercase, and pasting can add extra spaces
        code = request.args.get("code", "").strip().lower()
        household = get_household(app.config["DB"], code)
        # no household with that code, show the home page with a message
        if household is None:
            return render_template("index.html", error="No household found with that code."), 404

        return redirect("/h/" + code)

    @app.route("/h/<slug>/generate", methods=["POST"])
    def generate_schedule(slug):
        household = get_household(app.config["DB"], slug)
        if household is None:
            abort(404)

        roommates = list_roommates(app.config["DB"], household["_id"])
        chores = list_chores(app.config["DB"], household["_id"])

        if not roommates:
            return render_template(
                "household.html",
                household=household,
                roommates=roommates,
                chores=chores,
                days=DAYS,
                error="Add at least one roommate before generating a schedule.",
            ), 400
        if not chores:
            return render_template(
                "household.html",
                household=household,
                roommates=roommates,
                chores=chores,
                days=DAYS,
                error="Add at least one chore before generating a schedule.",
            ), 400

        rotation_roommates = [
            {"name": roommate["name"], "free_days": roommate["free_days"]}
            for roommate in roommates
        ]
        rotation_chores = [
            {
                "name": chore["name"],
                "times_per_week": chore["times_per_week"],
                "start_date": chore["start_date"],
                "end_date": chore["end_date"],
            }
            for chore in chores
        ]
        edit_url = request.url_root.rstrip("/") + "/h/" + slug

        try:
            rotation = call_rotation(rotation_roommates, rotation_chores)
            links = call_calendar(
                rotation["assignments"],
                edit_url,
            )
        except (KeyError, ServiceError) as exc:
            return render_template(
                "household.html",
                household=household,
                roommates=roommates,
                chores=chores,
                days=DAYS,
                error=f"Could not generate schedule: {exc}",
            ), 502

        save_schedule(
            app.config["DB"],
            household["_id"],
            rotation["assignments"],
            rotation["unassigned"],
            links,
        )
        return redirect("/h/" + slug + "/schedule")

    @app.route("/h/<slug>/schedule")
    def schedule_page(slug):
        db = app.config["DB"]
        household = get_household(db, slug)
        if household is None:
            abort(404)

        schedule = get_schedule(db, household["_id"])
        assignments = {}
        if schedule:
            for slot in schedule["assignments"]:
                assignments.setdefault(slot["person"], []).append(slot)
        roommates = list_roommates(db, household["_id"])
        current_names = {roommate["name"] for roommate in roommates}
        for name in assignments:
            if name not in current_names:
                roommates.append({"name": name})

        return render_template(
            "schedule.html",
            household=household,
            schedule=schedule,
            roommates=roommates,
            assignments=assignments,
            day_names=DAY_NAMES,
        )

    return app

if __name__ == "__main__":
    create_app().run(debug=True, port=5000)
