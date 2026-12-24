
import altair as alt
import pandas as pd

COLORS = ["#0D9488", "#2563EB"]

def city_chart(orders):
    data = orders.groupby("city").size().rename("orders").reset_index()
    return alt.Chart(data).mark_bar(color=COLORS[0]).encode(
        x=alt.X("city:N", sort="-y", title="City"),
        y=alt.Y("orders:Q", title="Delivered orders", scale=alt.Scale(zero=True)),
        tooltip=[
            alt.Tooltip("city:N", title="City"),
            alt.Tooltip("orders:Q", title="Orders", format=",d")
        ]
    ).properties(height=320)

def weekly_chart(orders, weeks, bands):
    index = pd.MultiIndex.from_product(
        [range(weeks[0], weeks[1] + 1), bands],
        names=["week", "hour_band"]
    )
    data = orders.groupby(["week", "hour_band"]).size().reindex(
        index, fill_value=0
    ).rename("orders").reset_index()

    return alt.Chart(data).mark_line(point=True).encode(
        x=alt.X("week:O", title="Study week"),
        y=alt.Y("orders:Q", title="Delivered orders", scale=alt.Scale(zero=True)),
        color=alt.Color(
            "hour_band:N",
            title="Order period",
            scale=alt.Scale(domain=["Night", "Day"], range=COLORS)
        ),
        tooltip=[
            alt.Tooltip("week:O", title="Week"),
            alt.Tooltip("hour_band:N", title="Period"),
            alt.Tooltip("orders:Q", title="Orders", format=",d")
        ]
    ).properties(height=320)

def hourly_chart(orders):
    data = orders.groupby("hour").size().reindex(
        range(24), fill_value=0
    ).rename("orders").reset_index()

    data["period"] = data["hour"].map(
        lambda h: "Night" if h < 4 else "Day"
    )

    return alt.Chart(data).mark_bar().encode(
        x=alt.X("hour:O", title="Hour of day (IST)"),
        y=alt.Y("orders:Q", title="Delivered orders", scale=alt.Scale(zero=True)),
        color=alt.Color(
            "period:N",
            title="Order period",
            scale=alt.Scale(domain=["Night", "Day"], range=COLORS)
        ),
        tooltip=[
            alt.Tooltip("hour:O", title="Hour (IST)"),
            alt.Tooltip("orders:Q", title="Orders", format=",d")
        ]
    ).properties(height=320)
