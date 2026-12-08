# Sweet Cravings Bakery

A bakery ordering and management website built with HTML, CSS, JavaScript, Python FastAPI, SQLAlchemy and SQLite.

## Project structure

```text
Sweet-Cravings-Bakery/
├── main.py
├── requirements.txt
├── README.md
├── .env.example
├── .gitignore
├── bakery.db                 # generated automatically on first run
└── static/
    ├── index.html
    ├── login.html
    ├── admin.html
    └── uploads/
        └── .gitkeep
```

## Requirements

- Python 3.10 or newer
- VS Code (recommended)

## Run on Windows (VS Code terminal / PowerShell)

1. Extract the ZIP file and open the `Sweet-Cravings-Bakery` folder in VS Code.
2. Open **Terminal → New Terminal**.
3. Create a virtual environment:

   ```powershell
   py -m venv .venv
   ```

4. Activate it:

   ```powershell
   .\.venv\Scripts\Activate.ps1
   ```

   If PowerShell blocks activation, run this in the current terminal and activate again:

   ```powershell
   Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
   .\.venv\Scripts\Activate.ps1
   ```

5. Install packages:

   ```powershell
   python -m pip install --upgrade pip
   pip install -r requirements.txt
   ```

6. Set a development secret and start the server:

   ```powershell
   $env:SECRET_KEY = "replace-this-with-a-long-random-secret"
   uvicorn main:app --reload
   ```

7. Open these URLs:

   - Website: http://127.0.0.1:8000/
   - Login / registration: http://127.0.0.1:8000/login.html
   - Admin dashboard: http://127.0.0.1:8000/admin.html
   - API documentation: http://127.0.0.1:8000/docs

Keep the terminal running while using the website. Press **Ctrl + C** to stop the server.

## Run on Ubuntu / Linux / macOS

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
export SECRET_KEY="replace-this-with-a-long-random-secret"
uvicorn main:app --reload
```

Then visit http://127.0.0.1:8000/

## Admin login

The first run creates a default administrator account:

- Email: `admin@bakery.com`
- Password: `admin123`

Change these before using the project beyond a local demo. You can set custom credentials **before the first database is created**:

Windows PowerShell:
```powershell
$env:ADMIN_EMAIL = "your-admin@example.com"
$env:ADMIN_PASSWORD = "your-strong-password"
```

Linux/macOS:
```bash
export ADMIN_EMAIL="your-admin@example.com"
export ADMIN_PASSWORD="your-strong-password"
```

The default admin account is seeded only when the users table is empty. Changing these variables later does not change an existing account.

## Database

SQLite is used automatically. The `bakery.db` file and tables are created when the server starts for the first time.

Optional MySQL configuration (create the database `BakeryDB` first):

Windows PowerShell:
```powershell
$env:DATABASE_URL = "mysql+pymysql://username:password@localhost/BakeryDB"
```

Linux/macOS:
```bash
export DATABASE_URL="mysql+pymysql://username:password@localhost/BakeryDB"
```

Then start the server as usual.

## Main features

- Customer registration and login
- Product catalogue and category filtering
- Shopping cart and checkout
- Order history and order status tracking
- Custom cake booking
- Customer reviews
- Admin login
- Admin order management
- Product and stock management
- Product image upload

## Important notes

- The `Pay online (demo)` option is not a real payment gateway. It only marks the payment as a demo payment. Do not use it to collect real payments.
- Guest mode is for browsing. Placing orders, booking custom cakes and posting reviews require a customer account.
- This is a local-development/student project starter. Before public deployment, add stronger validation, rate limiting, HTTPS, secure secret management, upload size limits and production database backups.


## Product offers

The 13 starter products have promotional discounts. The menu shows the original price,
discount percentage, offer label, and discounted price. Discounted prices are used when
items are added to an order. The checkout coupon `SWEET20` applies a further 20% discount
to the discounted subtotal.

Administrators can edit each product's offer percentage and offer text in the Products
section of the admin dashboard. Offer percentages should be between 0 and 90.
# sweet-cravings-bakery-optimized
