
from time import perf_counter
from streamlit.testing.v1 import AppTest


app = AppTest.from_file(
    "dashboard.py",
    default_timeout=30
)


def measure(label):

    start = perf_counter()

    app.run()

    elapsed = perf_counter() - start

    errors = len(app.exception)

    status = (
        "PASS"
        if elapsed <= 2 and errors == 0
        else "FAIL"
    )

    print(
        f"{label}: "
        f"{elapsed:.3f} seconds | "
        f"Errors: {errors} | "
        f"{status}"
    )


print("\nDashboard Interaction Benchmark")
print("-" * 65)


# Test 1: Initial execution

measure("Initial execution")


# Test 2: Select service area

app.selectbox[0].set_value("CHERTHALA")

measure("Service area filter")


# Test 3: Select complaint category

app.selectbox[1].set_value("NO INTERNET")

measure("Combined area and issue filters")


# Test 4: Weekly reporting

app.radio[0].set_value("Weekly")

measure("Weekly reporting")


# Test 5: Monthly reporting

app.radio[0].set_value("Monthly")

measure("Monthly reporting")


# Test 6: Reset filters

app.selectbox[0].set_value("All Areas")

app.selectbox[1].set_value("All Issues")

app.radio[0].set_value("Daily")

measure("Reset all filters")


# Test 7: Previously selected area

app.selectbox[0].set_value("CHERTHALA")

measure("Repeated service area filter")


print("-" * 65)
print("Benchmark completed.")
