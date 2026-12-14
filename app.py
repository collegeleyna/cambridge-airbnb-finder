
"""
Cambridge Airbnb Finder
Leyna Nguyen | CS230-5
Dataset: airbnb_camb_listings.csv
AI coding partner: ChatGPT
App URL: https://cambridge-airbnb-finder-7fwybprirqs5yimzdzvm68.streamlit.app/
"""

# #[DEPLOY]
# Link: https://cambridge-airbnb-finder-7fwybprirqs5yimzdzvm68.streamlit.app
# I uploaded app.py, airbnb_camb_listings.csv, and
# requirements.txt to GitHub.
# I used a relative file path so the CSV could load
# when Streamlit published my website.
# I checked that the app loaded with the map and listings.

from pathlib import Path
import pandas as pd
import streamlit as st


def load_listings(filename):
    """Read the Airbnb data and clean the columns we use."""
    data = pd.read_csv(filename)

    # #[STR_CLEAN] EXTRA CREDIT - IDENTIFY & EXPLAIN
    # Split each name into words, then join them with one space.
    # This fixes repeated spaces in the actual Airbnb listing names.
    data["name"] = data["name"].fillna("Unnamed listing")
    data["name"] = data["name"].str.split().str.join(" ")

    for column in ["price", "minimum_nights", "latitude", "longitude"]:
        data[column] = pd.to_numeric(data[column], errors="coerce")

    data = data.dropna(subset=["price", "minimum_nights"])
    data = data[(data["price"] >= 0) & (data["minimum_nights"] >= 1)]
    return data


# #[INPUT_CHECK] AUGMENT - An additional 30-night limit is included.
# if statements reject missing, decimal, and out-of-range values.
# try/except gives a useful message for values that are not numbers.
def check_nights(value):
    if value is None or isinstance(value, bool):
        raise ValueError("Please enter a whole number from 1 to 30.")

    try:
        nights = int(value)
    except (TypeError, ValueError):
        raise ValueError("Please enter a whole number of nights.")

    if str(value).strip() != str(nights):
        raise ValueError("The number of nights must be a whole number.")
    if nights < 1 or nights > 30:
        raise ValueError("Choose between 1 and 30 nights.")
    return nights


# #[REUSE_FUNC] REVISE / REWRITE - Simplified AI's earlier search logic.
# The separate if statements make each filter easier to understand.
# Defaults allow one function to serve the map/table and room-type chart.
# Review this change yourself before claiming it as your own rewrite.
def filter_listings(data, areas=None, max_price=None, room_type="All", nights=1):
    nights = check_nights(nights)
    result = data.copy()

    if areas is not None:
        result = result[result["neighbourhood"].isin(areas)]
    if max_price is not None:
        result = result[result["price"] <= max_price]
    if room_type != "All":
        result = result[result["room_type"] == room_type]
    result = result[result["minimum_nights"] <= nights]
    return result


# #[MANUAL_CALC] IDENTIFY & EXPLAIN
# This loop adds prices and counts listings, then finds the average.
# The website checks its answer against Pandas .mean().
def manual_average(prices):
    total = 0
    count = 0
    for price in prices:
        total = total + price
        count = count + 1
    if count == 0:
        return None
    return total / count


# START OF THE STREAMLIT WEBSITE
st.set_page_config(page_title="Cambridge Airbnb Finder", page_icon="🏠", layout="wide")
st.title("Cambridge Airbnb Finder")
st.write("Find Cambridge Airbnb listings by neighborhood, price, room type, and length of stay.")
st.caption("For students and tourists. These listings are historical, not live availability.")

file = Path(__file__).parent / "airbnb_camb_listings.csv"
try:
    listings = load_listings(file)
except (FileNotFoundError, pd.errors.EmptyDataError, KeyError) as error:
    st.error(f"Could not load the Airbnb file: {error}")
    st.stop()
if listings.empty:
    st.error("No listings have usable prices and minimum stays.")
    st.stop()

# #[LIST_COMP] IDENTIFY & EXPLAIN
# Use actual neighborhood names, skipping missing or blank entries.
# sorted() puts the names in alphabetical order for the multiselect.
neighborhoods = sorted([
    place for place in listings["neighbourhood"].dropna().unique()
    if str(place).strip() != ""
])
rooms = ["All"] + sorted(listings["room_type"].dropna().unique().tolist())

# #[DICT_DRIVEN] EXTRA CREDIT - IDENTIFY & EXPLAIN
# One dictionary controls both the map colors and chart labels.
# The keys are the actual room-type values in the CSV.
room_styles = {
    "Entire home/apt": {"color": "#2875ba", "label": "Entire home or apt"},
    "Private room": {"color": "#e18a35", "label": "Private room"},
    "Hotel room": {"color": "#8053ae", "label": "Hotel room"}
}

st.sidebar.header("Your preferences")
chosen_areas = st.sidebar.multiselect("Neighborhoods", neighborhoods, default=neighborhoods)
max_price = st.sidebar.slider("Maximum nightly price ($)", 0, 1000, 200, step=25)
chosen_room = st.sidebar.selectbox("Room type", rooms)
nights = st.sidebar.slider("Number of nights", 1, 30, 3)
st.sidebar.caption("Nightly prices do not include taxes or additional fees.")

if not chosen_areas:
    st.warning("Please select at least one neighborhood.")
    st.stop()

try:
    matching = filter_listings(listings, chosen_areas, max_price, chosen_room, nights)
except ValueError as error:
    st.error(str(error))
    st.stop()

# QUESTION 1: MAP AND LISTINGS
st.header("1. Which listings match my budget?")
st.metric("Matching listings", len(matching))
if matching.empty:
    st.info("No listings match. Try increasing the price or changing your choices.")
else:
    map_data = matching.dropna(subset=["latitude", "longitude"]).copy()
    if not map_data.empty:
        # The dictionary supplies a color for each room type.
        map_data["dot_color"] = [
            room_styles[room]["color"] for room in map_data["room_type"]
        ]
        map_data["dot_size"] = 80 + map_data["price"] / 4
        st.map(map_data, latitude="latitude", longitude="longitude",
               color="dot_color", size="dot_size")
        st.caption("Blue: entire homes; orange: private rooms; purple: hotel rooms. Larger dots cost more.")
    else:
        st.warning("No matching listings have map coordinates.")

    st.dataframe(
        matching[["name", "neighbourhood", "room_type", "price", "minimum_nights"]]
        .sort_values("price"),
        hide_index=True, use_container_width=True
    )

# QUESTION 2: AVERAGE PRICE CHART
st.header("2. Which neighborhoods have higher average nightly prices?")
if matching.empty:
    st.info("There are no matching prices to compare.")
else:
    averages = matching.groupby("neighbourhood")["price"].mean().sort_values()
    st.bar_chart( averages,
    horizontal=True,
    x_label="Neighborhood",
    y_label="Average nightly price ($)",
    color="#2875ba")
    loop_average = manual_average(matching["price"])
    pandas_average = matching["price"].mean()
    st.write(f"Average using a loop: ${loop_average:.2f}")
    st.write(f"Average using Pandas: ${pandas_average:.2f}")
    st.caption(f"The two averages match to the nearest cent: {abs(loop_average - pandas_average) < 0.01}")

# QUESTION 3: ROOM TYPE CHART
st.header("3. Which room types allow my selected stay?")
st.write(f"Comparing listings that allow a stay of {nights} night(s).")
room_matches = filter_listings(listings, chosen_areas, max_price, "All", nights)
if room_matches.empty:
    st.info("No room types match your choices.")
else:
    counts = room_matches["room_type"].value_counts()
    # The same dictionary supplies readable labels for the chart.
    labels = {}
    for room in room_styles:
        labels[room] = room_styles[room]["label"]
    display_counts = counts.rename(index=labels)
    st.bar_chart(
    display_counts,
    horizontal=True,
    x_label="Room type",
    y_label="Number of listings",
    color="#e18a35")
    st.dataframe(display_counts.rename("Listing count"))

st.divider()
st.caption("Historical listings, not live bookings. Minimum-stay eligibility does not guarantee availability.")
