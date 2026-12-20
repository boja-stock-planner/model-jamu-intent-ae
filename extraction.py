from customers import find_customers
from entities import find_quantities
from periods import find_periods
from products import find_products


def extract(text, today, master):
  """Every entity in one chat sentence.

  master: {"produk": [{"id", "nama", "alias"}], "pemesan": [{"id", "nama", "area"}]}
  today: a date or "YYYY-MM-DD" (never read from the clock here, so tests stay stable)

  Lists, not single values: Express uses the first item, the rest are for comparisons
  ("minggu ini dibanding minggu lalu"). Nothing is guessed: unclear matches go to ambigu.
  """
  products = find_products(text, master.get("produk") or [])
  customers = find_customers(text, master.get("pemesan") or [])

  return {
    "produk": products["produk"],
    "pemesan": customers["pemesan"],
    "periode": find_periods(text, today),
    "jumlah": find_quantities(text),
    "ambigu": products["ambigu"] + customers["ambigu"],
  }
