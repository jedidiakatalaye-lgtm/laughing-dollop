# Who buys again within 30 days?

A customer who joined nine days ago has had less time to return. Counting them as a lost customer can make recent cohorts look worse. This FastAPI service reports pending customers separately.

## Run locally with Python 3.12

From the retention directory in a virtual environment:

```sh
python -m pip install -r requirements.txt
python -m unittest -v
python -m uvicorn main:app
```

In another terminal in the same directory:

```sh
curl -X POST http://127.0.0.1:8000/retention -H "Content-Type: application/json" --data-binary @example.json
```

Interactive docs are at http://127.0.0.1:8000/docs.

## Read the result

The synthetic [example](example.json) returns **50%** for January. A bought again on day 30. B's duplicate record is removed. C is pending. Counting C too early would give 33.3% across all customers.

## Metric and limits

- Supply complete order history through as_of, one row per completed order, up to 10,000 rows. Exclude refunds and cancellations upstream. Use anonymous IDs.
- The first observed purchase sets acquisition month. Missing earlier history can misclassify existing customers.
- Divide eligible customers with a second distinct order on days 0 through days inclusive by all eligible customers in that month. The window defaults to 30 days and supports 1–365 days.
- A month may be partially observed. Wait until every buyer qualifies before comparing full months.
- Conflicting IDs and future purchases return HTTP 422. This local demo has no authentication or persistent storage.

[Implementation](main.py) · [Endpoint tests](test_api.py)
