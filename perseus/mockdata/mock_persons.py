import random

from perseus.config import DEMO_REDUCED_MOCK_DATA
from perseus.datamanager import DatabaseManager, Person, Country


def mock_persons():
    firstnames = [
        "Isaac",
        "David",
        "Sebastian",
        "Noah",
        "Ava",
        "Joseph",
        "Aurora",
        "Jack",
        "Benjamin",
        "Aria",
        "Olivia",
        "Scarlett",
        "Zoey",
        "Caden",
        "Lily",
        "Sophia",
        "Harper",
        "Logan",
        "Ryan",
        "Grayson",
        "Ethan",
        "Alexander",
        "Emma",
        "Mason",
        "Chloe",
        "James",
        "Nathan",
        "Hannah",
        "Victoria",
        "Elijah",
        "Matthew",
        "Mateo",
        "Daniel",
        "Sofia",
        "Penelope",
        "Grace",
        "Mia",
        "Isabella",
        "Elizabeth",
        "Jackson",
        "Amelia",
        "Luna",
        "Madison",
        "Michael",
        "Aiden",
        "Emily",
        "Abigail",
        "Liam",
        "Lucas",
        "Evelyn",
    ]

    lastnames = [
        "King",
        "Hall",
        "Rodriguez",
        "Baker",
        "Torres",
        "Moore",
        "Roberts",
        "Thomas",
        "Carter",
        "Sanchez",
        "Smith",
        "Ramirez",
        "Nelson",
        "Hernandez",
        "Allen",
        "Young",
        "Williams",
        "Walker",
        "Gonzalez",
        "Johnson",
        "Garcia",
        "Mitchell",
        "Campbell",
        "Clark",
        "Adams",
        "Green",
        "Wilson",
        "Nguyen",
        "Harris",
        "Lee",
        "Rivera",
        "White",
        "Miller",
        "Martinez",
        "Davis",
        "Thompson",
        "Jackson",
        "Perez",
        "Wright",
        "Lewis",
        "Anderson",
        "Robinson",
        "Flores",
        "Taylor",
        "Lopez",
        "Brown",
        "Martin",
        "Hill",
        "Scott",
        "Jones",
    ]
    db_manager = DatabaseManager()

    mockdata_count: int = 10 if DEMO_REDUCED_MOCK_DATA else 100

    titles = [None, "Dr.", "Prof. Dr."]

    for i in range(mockdata_count):
        firstname = random.choice(firstnames)
        lastname = random.choice(lastnames)
        db_manager.add_item(
            Person(
                username=f"{firstname}.{lastname}",
                title=titles[
                    i % len(titles)
                ],  # deterministic cycle so demo data always contains both titled and untitled people
                firstname=firstname,
                lastname=lastname,
                email=f"{firstname}.{lastname}@mail-provider.com",
                homepage=f"https://example-university.com/person/{firstname}-{lastname}",
                nationalities=[random.choice(list(Country))],
            )
        )
