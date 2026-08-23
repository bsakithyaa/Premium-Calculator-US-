import datetime
import mysql.connector
from us_state import STATE_RATES

VEHICLE_BASE_RATES = {
    "sedan": 1847, "suv": 1830, "truck": 1731, "coupe": 2082,
    "convertible": 2082, "van": 1830, "wagon": 1847, "hatchback": 1847,
}
DEFAULT_STATE_RATE = 1847  # (used if state not found)

VEHICLE_AGE_FACTORS = [
    (2, 1.15),   # 0-2 years old
    (5, 1.05),   # 3-5 years old
    (10, 1.00),  # 6-10 years old: baseline
    (15, 0.90),  # 11-15 years old
    (float("inf"), 0.80),  # 16+ years old
]


def get_vehicle_age_factor(model_year, current_year=None):
    if current_year is None:
        current_year = datetime.datetime.now().year
    age = max(0, current_year - model_year)
    for max_age, factor in VEHICLE_AGE_FACTORS:
        if age <= max_age:
            return factor
    return VEHICLE_AGE_FACTORS[-1][1]

BODY_STYLE_LABELS = {
    "sedan": "sedan",
    "suv": "suv",
    "crossover": "suv",
    "pickup": "truck",
    "truck": "truck",
    "coupe": "coupe",
    "convertible": "convertible",
    "van/minivan": "van",
    "van": "van",
    "minivan": "van",
    "wagon": "wagon",
    "hatchback": "hatchback",
}


def normalize_body_style(label):
    return BODY_STYLE_LABELS.get(label.strip().lower(), "sedan")


def parse_body_styles(raw):
    raw = raw.strip().strip("[]")
    labels = [p.strip().strip('"') for p in raw.split(",") if p.strip()]
    return list(dict.fromkeys(normalize_body_style(label) for label in labels))


def load_car_data():
    conn = mysql.connector.connect(
        host="localhost",
        user="root",
        password= "  ",   #password
        database="car_data_db",
    )
    cursor = conn.cursor(dictionary=True)
    cursor.execute('SELECT make, model, body_styles FROM car_models')
    rows = cursor.fetchall()
    cursor.close()
    conn.close()

    car_data = []
    for r in rows:
        car_data.append({
            "brand": r["make"],
            "model": r["model"],
            "body_styles": parse_body_styles(r["body_styles"]),
        })
    return car_data

_SAMPLE_CAR_DATA = [
    {"brand": "Toyota", "model": "Camry", "body_styles": ["sedan"]},
    {"brand": "Ford", "model": "F-150", "body_styles": ["truck"]},
    {"brand": "Audi", "model": "A5", "body_styles": ["coupe", "convertible", "sedan"]},
]

FACTORS = {
    "territory": {"urban": 1.3, "suburban": 1.0, "rural": 0.85},
    "driver_class": {
        "16-19": 1.50, "20-24": 1.30, "25-34": 1.10,
        "35-50": 1.0, "51-60": 1.10, "61+": 1.25,
        "married": 0.95
    },
    "driving_record": {"clean": 1.0, "minor_violation": 1.15, "major_violation": 1.4, "dui": 2.0},
    "credit_score": {"excellent": 0.9, "good": 1.0, "fair": 1.2, "poor": 1.5},
    "coverage_limit": {"state_min": 1.0, "standard": 1.2, "high": 1.5},}

COVERAGE_BASE_SPLIT = {
    "liability": 0.45, "collision": 0.30,
    "comprehensive": 0.15, "uninsured_motorist": 0.10,
}
COVERAGE_RULES = {
    "liability": {"deductible": False, "coverage_limit": True},
    "collision": {"deductible": True, "coverage_limit": False},
    "comprehensive": {"deductible": True, "coverage_limit": False},
    "uninsured_motorist": {"deductible": False, "coverage_limit": True},
}
POLICY_FEES = 50


def find_car(brand, model, car_data):
    for car in car_data:
        if (car["brand"].lower() == brand.lower()
                and car["model"].lower() == model.lower()):
            return car
    return None

def get_driver_band(age):
    if 16 <= age <= 19: return "16-19"
    if 20 <= age <= 24: return "20-24"
    if 25 <= age <= 34: return "25-34"
    if 35 <= age <= 50: return "35-50"
    if 51 <= age <= 60: return "51-60"
    return "61+"


def price_coverage(coverage, base_amount, territory, age_band, married,
                    record, credit, coverage_limit, deductible):
    rules = COVERAGE_RULES[coverage]
    price = base_amount
    price *= FACTORS["territory"][territory]
    price *= FACTORS["driver_class"][age_band]
    if married:
        price *= FACTORS["driver_class"]["married"]
    price *= FACTORS["driving_record"][record]
    price *= FACTORS["credit_score"][credit]
    if rules["coverage_limit"]:
        price *= FACTORS["coverage_limit"][coverage_limit]
    if rules["deductible"]:
        price *= max(0.7, 1 - (deductible / 5000))
    return price


def usd(value):
    return f"${value:,.2f}"

def calculate_us_premium(car, state, territory, age, married, record, credit,
                          coverage_limit, deductible, discounts, coverages,
                          mileage, claims):
    age_band = get_driver_band(age)

    state_rate = STATE_RATES.get(state.lower(), DEFAULT_STATE_RATE)
    multiplier = state_rate / DEFAULT_STATE_RATE
    age_factor = get_vehicle_age_factor(car["year"])
    adjusted_base_rate = car["base_rate"] * multiplier * age_factor

    coverage_premiums = {}
    for coverage in coverages:
        base_amount = adjusted_base_rate * COVERAGE_BASE_SPLIT[coverage]
        price = price_coverage(coverage, base_amount, territory, age_band, married,
                                record, credit, coverage_limit, deductible)
        # Mileage and claims history raise risk across every coverage type equally.
        if mileage > 15000:
            price *= 1.1
        elif mileage < 7500:
            price *= 0.95
        if claims > 0:
            price *= (1 + 0.2 * claims)
        price *= (1 - discounts / 100)
        coverage_premiums[coverage] = round(price, 2)

    total = sum(coverage_premiums.values()) + POLICY_FEES

    coverage_premiums_display = {c: usd(v) for c, v in coverage_premiums.items()}

    return {
        "Car": f"{car['brand']} {car['model']} {car['year']} ({car['body_style'].title()})",
        "State": state,
        "Driver Age": age, "Driver Class Band": age_band,
        "Married": married, "Territory": territory,
        "Driving Record": record, "Credit Score": credit,
        "Vehicle Age Rate Factor": age_factor,
        "Coverage Limit": coverage_limit, "Deductible": usd(deductible),
        "Annual Mileage": mileage, "Claims in Last 5 Years": claims,
        "Discounts Applied (%)": discounts,
        "Coverage Premiums": coverage_premiums_display,
        "Policy Fees": usd(POLICY_FEES),
        "Total Annual Premium": usd(total),
    }


def main():
    print("US Car Insurance Premium Calculator")

    try:
        car_data = load_car_data()
        print("Loaded car data from MySQL.")
    except Exception as e:
        print(f"Could not connect to MySQL ({e}); using sample data instead.")
        car_data = _SAMPLE_CAR_DATA

    car = ask_car(car_data)

    state = ask_text("State")
    territory = ask_choice("Territory", FACTORS["territory"].keys())
    age = ask_int("Driver age", min_val=16, max_val=100)
    married = ask_yes_no("Married?", default=False)
    record = ask_choice("Driving record", FACTORS["driving_record"].keys())
    credit = ask_choice("Credit score", FACTORS["credit_score"].keys())
    coverage_limit = ask_choice("Coverage limit", FACTORS["coverage_limit"].keys())
    deductible = ask_int("Deductible ($)", min_val=0, max_val=5000)
    discounts = ask_int("Discounts (% off, 0-100)", min_val=0, max_val=100)
    mileage = ask_int("Annual mileage", min_val=0, max_val=200000)
    claims = ask_int("Claims in last 5 years", min_val=0, max_val=20)
    coverages = ask_coverages()

    result = calculate_us_premium(
        car=car,
        state=state,
        territory=territory,
        age=age,
        married=married,
        record=record,
        credit=credit,
        coverage_limit=coverage_limit,
        deductible=deductible,
        discounts=discounts,
        coverages=coverages,
        mileage=mileage,
        claims=claims,
    )

    print("\n--- Premium Estimate ---")
    print(f"Car: {result['Car']}")
    print(f"State: {result['State']}")
    print(f"Driver Age: {result['Driver Age']} (Class Band: {result['Driver Class Band']})")
    print(f"Married: {result['Married']}")
    print(f"Territory: {result['Territory']}")
    print(f"Driving Record: {result['Driving Record']}")
    print(f"Credit Score: {result['Credit Score']}")
    print(f"Vehicle Age Rate Factor: {result['Vehicle Age Rate Factor']}")
    print(f"Coverage Limit: {result['Coverage Limit']}")
    print(f"Deductible: {result['Deductible']}")
    print(f"Annual Mileage: {result['Annual Mileage']}")
    print(f"Claims in Last 5 Years: {result['Claims in Last 5 Years']}")
    print(f"Discounts Applied: {result['Discounts Applied (%)']}%")
    print("Coverage Premiums:")
    for coverage, amount in result["Coverage Premiums"].items():
        print(f"  {coverage.replace('_', ' ').title()}: {amount}")
    print(f"Policy Fees: {result['Policy Fees']}")
    print(f"Total Annual Premium: {result['Total Annual Premium']}")


def ask_text(prompt, default=None):
    suffix = f" [{default}]" if default is not None else ""
    val = input(f"{prompt}{suffix}: ").strip()
    return val if val else default


def ask_int(prompt, min_val=None, max_val=None, default=None):
    suffix = f" [{default}]" if default is not None else ""
    while True:
        raw = input(f"{prompt}{suffix}: ").strip()
        if not raw and default is not None:
            return default
        try:
            val = int(raw)
        except ValueError:
            print("  Please enter a whole number.")
            continue
        if min_val is not None and val < min_val:
            print(f"  Must be at least {min_val}.")
            continue
        if max_val is not None and val > max_val:
            print(f"  Must be at most {max_val}.")
            continue
        return val


def ask_yes_no(prompt, default=False):
    suffix = " [y/n]"
    while True:
        raw = input(f"{prompt}{suffix}: ").strip().lower()
        if not raw:
            return default
        if raw in ("y", "yes"):
            return True
        if raw in ("n", "no"):
            return False
        print("  Please answer y or n.")


def ask_choice(prompt, options, default=None):
    options = list(options)
    label = "/".join(options)
    suffix = f" [{default}]" if default else ""
    while True:
        raw = input(f"{prompt} ({label}){suffix}: ").strip().lower()
        if not raw and default:
            return default
        if raw in options:
            return raw
        print(f"  Please choose one of: {label}")


def ask_coverages():
    all_coverages = list(COVERAGE_RULES.keys())
    print(f"Coverages available: {', '.join(all_coverages)}")
    raw = input("Which coverages? (comma-separated, blank = all): ").strip().lower()
    if not raw:
        return all_coverages
    chosen = [c.strip() for c in raw.split(",") if c.strip()]
    invalid = [c for c in chosen if c not in all_coverages]
    if invalid:
        print(f"  Ignoring unknown coverage(s): {', '.join(invalid)}")
    valid = [c for c in chosen if c in all_coverages]
    return valid if valid else all_coverages


def ask_car(car_data):
    while True:
        brand = ask_text("Car brand")
        model = ask_text("Car model")
        car = find_car(brand, model, car_data)
        if not car:
            print(f"  '{brand} {model}' not found in the car data. Please try again.\n")
            continue

        available_styles = car["body_styles"]
        if len(available_styles) == 1:
            body_style = available_styles[0]
            print(f"  Body style: {body_style.title()}")
        else:
            print(f"  {car['brand']} {car['model']} is available as: "
                  f"{', '.join(s.title() for s in available_styles)}")
            body_style = ask_choice("Body style", available_styles)

        year = ask_int("Car year", min_val=1980, max_val=2027)

        return {
            "brand": car["brand"],
            "model": car["model"],
            "body_style": body_style,
            "base_rate": VEHICLE_BASE_RATES[body_style],
            "year": year,
        }


if __name__ == "__main__":
    main()
