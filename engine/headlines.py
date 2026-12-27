"""Invented headlines for the hints about each company.

The hint itself (good, bad or none) comes from `credit`. The headline only gives it words, so it
tells the player nothing more than the hint does.
"""

import random

BAD = {
    "Healthcare": ("A public insurer cuts what it pays", "Two clinics close for lack of staff", "An inspection finds serious problems"),
    "Software": ("A large client moves to a rival", "A long outage angers customers", "New product delayed by a year"),
    "Food": ("Ingredient prices jump", "A supermarket chain drops its products", "Product recall in three countries"),
    "Retail": ("Christmas sales disappoint", "Twenty stores to close", "Shoppers move to cheaper rivals"),
    "Packaging": ("Its biggest customer switches supplier", "Energy bill doubles at the main factory", "New rules ban one of its products"),
    "Telecoms": ("Customers leave after a price rise", "Network upgrade costs far more than planned", "A cheaper rival enters the market"),
    "Chemicals": ("Fire stops the main plant", "Orders from car makers fall", "Raw material costs rise sharply"),
    "Leisure": ("Bookings fall before the summer", "A rainy season empties its parks", "Families cut spending on trips"),
    "Education": ("Fewer students enrol this year", "A licence is under review", "Government cuts training grants"),
    "Logistics": ("Fuel costs eat into earnings", "Loses a contract with an online shop", "Drivers go on strike"),
    "Construction": ("Two large projects are cancelled", "New building permits fall", "A client delays a big payment"),
    "Business services": ("Loses its largest contract", "Clients cut outside spending", "The finance director resigns suddenly"),
}

GOOD = {
    "Healthcare": ("Wins a ten-year hospital contract", "Opens two busy new clinics"),
    "Software": ("Signs a large public client", "Customers renew in record numbers"),
    "Food": ("New product range sells out", "Wins shelf space in a big supermarket chain"),
    "Retail": ("Best sales in five years", "Online shop doubles its orders"),
    "Packaging": ("Wins a big order for recyclable boxes", "New factory opens ahead of plan"),
    "Telecoms": ("Customer numbers grow again", "Sells old masts and repays some debt"),
    "Chemicals": ("Signs a five-year supply contract", "New plant cuts its costs"),
    "Leisure": ("Record bookings for the summer", "New park is full from the first day"),
    "Education": ("Enrolment grows for the third year", "Wins a national training contract"),
    "Logistics": ("Wins a contract with a large online shop", "New warehouse is already full"),
    "Construction": ("Wins a large hospital project", "Order book is full for two years"),
    "Business services": ("Renews its largest contract", "Wins three new clients"),
}


# Measured by simulation in normal times; tests/test_credit.py keeps it true.
GUIDE = (
    "News is a warning, not a certainty. In normal times, about 1 in 8 high-risk companies with bad news stops paying "
    "in the next quarter. Without bad news, fewer than 1 in 100 do. For safer companies, bad news more often means "
    "they become riskier."
)


def headline(seed: int, issuer: str, sector: str, quarter: int, news: str) -> str:
    """The words for a hint. Empty when there is no news."""
    if not news:
        return ""
    choices = (BAD if news == "bad" else GOOD)[sector]
    return choices[int(random.Random(f"{seed}/headline/{issuer}/{quarter}").random() * len(choices))]
