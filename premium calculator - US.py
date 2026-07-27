# Car Insurance Premium Calculator (US)

CAR_DATA = [
    {"brand": "Toyota", "model": "Camry", "year": 2022, "base_rate": 1200, "vehicle_type": "sedan"},
    {"brand": "Honda", "model": "Civic", "year": 2021, "base_rate": 1100, "vehicle_type": "sedan"},
    {"brand": "Ford", "model": "F-150", "year": 2023, "base_rate": 1500, "vehicle_type": "truck"},
    {"brand": "Tesla", "model": "Model 3", "year": 2022, "base_rate": 1800, "vehicle_type": "electric"},
]

FACTORS = {
    "territory": {"urban": 1.3, "suburban": 1.0, "rural": 0.85},
    "driver_class": {
        "16-19": 1.50, "20-24": 1.30, "25-34": 1.10,
        "35-50": 1.0, "51-60": 1.10, "61+": 1.25,
        "married": 0.95
    },
    "vehicle": {"sedan": 1.0, "suv": 1.1, "truck": 1.2, "electric": 0.95},
    "driving_record": {"clean": 1.0, "minor_violation": 1.15, "major_violation": 1.4, "dui": 2.0},
    "credit_score": {"excellent": 0.9, "good": 1.0, "fair": 1.2, "poor": 1.5},
    "coverage_limit": {"state_min": 1.0, "standard": 1.2, "high": 1.5},
}

POLICY_FEES = 50

def find_car(brand, model, year):
    for car in CAR_DATA:
        if (car["brand"].lower() == brand.lower()
                and car["model"].lower() == model.lower()
                and car["year"] == year):
            return car
    return None

def apply_driver_class(premium, age, married):
    if 16 <= age <= 19:
        premium *= FACTORS["driver_class"]["16-19"]; band = "16-19"
    elif 20 <= age <= 24:
        premium *= FACTORS["driver_class"]["20-24"]; band = "20-24"
    elif 25 <= age <= 34:
        premium *= FACTORS["driver_class"]["25-34"]; band = "25-34"
    elif 35 <= age <= 50:
        premium *= FACTORS["driver_class"]["35-50"]; band = "35-50"
    elif 51 <= age <= 60:
        premium *= FACTORS["driver_class"]["51-60"]; band = "51-60"
    else:
        premium *= FACTORS["driver_class"]["61+"]; band = "61+"
    if married:
        premium *= FACTORS["driver_class"]["married"]
    return premium, band

def calculate_us_premium(car, territory, age, married, record, credit,
                         coverage, deductible, discounts, coverages, mileage, claims):
    premium = car["base_rate"] * FACTORS["territory"][territory]
    premium, age_band = apply_driver_class(premium, age, married)
    premium *= FACTORS["vehicle"][car["vehicle_type"]]
    premium *= FACTORS["driving_record"][record]
    premium *= FACTORS["credit_score"][credit]
    premium *= FACTORS["coverage_limit"][coverage]

    # Deductible factor (collision/comprehensive only)
    deductible_factor = max(0.7, 1 - (deductible / 5000))
    premium *= deductible_factor

    # Mileage
    if mileage > 15000: premium *= 1.1
    elif mileage < 7500: premium *= 0.95

    # Claims history
    if claims > 0: premium *= (1 + 0.2 * claims)

    # Discounts
    premium *= (1 - discounts / 100)

    coverage_premiums = {c: round(premium, 2) for c in coverages}
    total = sum(coverage_premiums.values()) + POLICY_FEES

    return {
        "Car": f"{car['brand']} {car['model']} {car['year']}",
        "Driver Age": age, "Driver Class Band": age_band,
        "Married": married, "Territory": territory,
        "Driving Record": record, "Credit Score": credit,
        "Coverage Limit": coverage, "Deductible": deductible,
        "Annual Mileage": mileage, "Claims in Last 5 Years": claims,
        "Discounts Applied (%)": discounts,
        "Coverage Premiums": coverage_premiums,
        "Policy Fees": POLICY_FEES,
        "Total Annual Premium": round(total, 2),
    }

def ask(prompt):
    return input(prompt).strip()

def ask_number(prompt, cast):
    while True:
        try:
            return cast(ask(prompt))
        except ValueError:
            print("Please enter a valid number.")

def main():
    print("US Car Insurance Premium Calculator")

    print("\nAvailable cars:")
    for c in CAR_DATA:
        print(f" {c['brand']} {c['model']} {c['year']}")

    brand = ask("Enter car brand: ")
    model = ask("Enter car model: ")
    year = ask_number("Enter car year (e.g., 2022): ", int)

    car = find_car(brand, model, year)
    if not car:
        print("Car not found. Please check spelling or choose from the available list.")
        return

    territory = ask("Enter territory (urban/suburban/rural): ").lower() or "suburban"
    age = ask_number("Enter driver age: ", int)
    married = ask("Married? (yes/no): ").lower() == "yes"
    record = ask("Driving record (clean/minor_violation/major_violation/dui): ").lower() or "clean"
    credit = ask("Credit score (excellent/good/fair/poor): ").lower() or "good"
    coverage = ask("Coverage limit (state_min/standard/high): ").lower() or "standard"
    deductible = ask_number("Enter deductible amount (e.g., 500, 1000): ", int)
    discounts = ask_number("Enter discount percentage (0–30): ", int)
    mileage = ask_number("Enter annual mileage (e.g., 12000): ", int)
    claims = ask_number("Enter number of claims in last 5 years: ", int)

    print("\nAvailable coverages: liability, collision, comprehensive, uninsured_motorist")
    raw = ask("Enter coverages separated by commas: ")
    coverages = [c.strip().lower() for c in raw.split(",") if c.strip()] or ["liability"]

    result = calculate_us_premium(car, territory, age, married, record, credit,
                                  coverage, deductible, discounts, coverages, mileage, claims)

    print("\n--- Premium Estimate ---")
    for k, v in result.items():
        print(f"{k}: {v}")

if __name__ == "__main__":
    main()
