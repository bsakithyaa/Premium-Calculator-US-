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

COVERAGE_BASE_SPLIT = {"liability": 0.45,
                       "collision": 0.30,
                       "comprehensive": 0.15,
                       "uninsured_motorist": 0.10
                       }
COVERAGE_RULES = {"liability": {"vehicle": False, "deductible": False, "coverage_limit": True},
                  "collision": {"vehicle": True,  "deductible": True,  "coverage_limit": False},
                  "comprehensive": {"vehicle": True,  "deductible": True,  "coverage_limit": False},
                  "uninsured_motorist": {"vehicle": False, "deductible": False, "coverage_limit": True},}
VALID_COVERAGES = set(COVERAGE_RULES)
POLICY_FEES = 50

def find_car(brand, model, year):
    for car in CAR_DATA:
        if (car["brand"].lower() == brand.lower()
                and car["model"].lower() == model.lower()
                and car["year"] == year):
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
                    record, credit, coverage_limit, deductible, car):
    rules = COVERAGE_RULES[coverage]
    price = base_amount
    price *= FACTORS["territory"][territory]
    price *= FACTORS["driver_class"][age_band]
    if married:
        price *= FACTORS["driver_class"]["married"]   # ✅ fixed
    price *= FACTORS["driving_record"][record]
    price *= FACTORS["credit_score"][credit]
    if rules["vehicle"]:
        price *= FACTORS["vehicle"][car["vehicle_type"]]
    if rules["coverage_limit"]:
        price *= FACTORS["coverage_limit"][coverage_limit]
    if rules["deductible"]:
        deductible_factor = max(0.7, 1 - (deductible / 5000))
        price *= deductible_factor
    return price

def calculate_us_premium(car, territory, age, married, record, credit,
                          coverage_limit, deductible, discounts, coverages,
                          mileage, claims):
    age_band = get_driver_band(age)
    coverage_premiums = {}
    for coverage in coverages:
        base_amount = car["base_rate"] * COVERAGE_BASE_SPLIT[coverage]
        price = price_coverage(coverage, base_amount, territory, age_band, married,
                                record, credit, coverage_limit, deductible, car)
        # Mileage and claims history raise risk across every coverage type equally.
        if mileage > 15000:
            price *= 1.1
        elif mileage < 7500:
            price *= 0.95
        if claims > 0:
            price *= (1 + 0.2 * claims)
        # Discounts apply last, after all risk-based pricing.
        price *= (1 - discounts / 100)
        coverage_premiums[coverage] = f"${round(price, 2)}"
    total = sum(float(v.strip("$")) for v in coverage_premiums.values()) + POLICY_FEES
    return {
        "Car": f"{car['brand']} {car['model']} {car['year']}",
        "Driver Age": age, "Driver Class Band": age_band,
        "Married": married, "Territory": territory,
        "Driving Record": record, "Credit Score": credit,
        "Coverage Limit": coverage_limit, "Deductible": f"${deductible}",
        "Annual Mileage": mileage, "Claims in Last 5 Years": claims,
        "Discounts Applied (%)": discounts,
        "Coverage Premiums": coverage_premiums,
        "Policy Fees": f"${POLICY_FEES}",
        "Total Annual Premium": f"${round(total, 2)}",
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
    if not any(c["brand"].lower() == brand.lower() for c in CAR_DATA):
        print("Invalid brand. Please check the spelling.")
        return
    model = ask("Enter car model: ")
    if not any(c["model"].lower() == model.lower() for c in CAR_DATA):
        print("Invalid model. Please check the spelling.")
        return
    year = ask_number("Enter car year (e.g., 2022): ", int)
    if not any(c["year"] == year for c in CAR_DATA):
        print("Invalid year. Not found in the data.")
        return
    car = find_car(brand, model, year)
    if not car:
        print("Car not found. Check the spelling or enter car from the list.")
        return
    territory = ask("Enter territory (urban/suburban/rural): ").lower() or "suburban"
    age = ask_number("Enter driver age: ", int)
    married = ask("Married? (yes/no): ").lower() == "yes"
    record = (ask("Driving record (clean/minor_violation/major_violation/dui): ").lower()
              or "clean")
    credit = ask("Credit score (excellent/good/fair/poor): ").lower() or "good"
    coverage_limit = (ask("Coverage limit (state_min/standard/high): ").lower() or
                      "standard")
    deductible = ask_number("Enter deductible amount (e.g., 500, 1000): ", int)
    discounts = ask_number("Enter discount percentage (0-30): ", int)
    mileage = ask_number("Enter annual mileage (e.g., 12000): ", int)
    claims = ask_number("Enter number of claims in last 5 years: ", int)
    print("\nAvailable coverages: liability, collision, comprehensive, uninsured_motorist")
    raw = ask("Enter coverages separated by commas: ")
    coverages = [c.strip().lower() for c in raw.split(",") if c.strip()]
    coverages = [c for c in coverages if c in VALID_COVERAGES] or ["liability"]
    result = calculate_us_premium(car, territory, age, married, record, credit,coverage_limit, deductible, discounts, coverages,mileage, claims)
    print("\n--- Premium Estimate ---")
    for k, v in result.items():
        print(f"{k}: {v}")
if __name__ == "__main__":
    main()