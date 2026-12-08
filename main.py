import os, json, hashlib, secrets, datetime as dt
from pathlib import Path
from typing import List
import jwt
from fastapi import FastAPI, Depends, HTTPException, Header, UploadFile, File
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from sqlalchemy import create_engine, Column, Integer, String, Float, Text, DateTime, Boolean
from sqlalchemy.orm import declarative_base, sessionmaker

# Resolve paths relative to this file so the app works from any terminal directory.
BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"
UPLOAD_DIR = STATIC_DIR / "uploads"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

# SQLite is the default. Set DATABASE_URL to use MySQL instead.
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///" + str(BASE_DIR / "bakery.db"))
engine_options = {"pool_pre_ping": True}
if DATABASE_URL.startswith("sqlite"):
    engine_options["connect_args"] = {"check_same_thread": False}
engine = create_engine(DATABASE_URL, **engine_options)
Session = sessionmaker(bind=engine)
Base = declarative_base()
SECRET = os.getenv("SECRET_KEY", "development-only-change-this-secret")
ADMIN_EMAIL = os.getenv("ADMIN_EMAIL", "admin@bakery.com").strip().lower()
ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "admin123")
STATUSES = ["Placed", "Baking", "Out for Delivery", "Delivered", "Cancelled"]

class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True); name = Column(String(100)); email = Column(String(150), unique=True)
    password = Column(String(200)); is_admin = Column(Boolean, default=False)
class Product(Base):
    __tablename__ = "products"
    id = Column(Integer, primary_key=True); name = Column(String(100)); category = Column(String(50))
    price = Column(Float); description = Column(Text, default=""); image = Column(String(300), default="")
    emoji = Column(String(8), default="🍰"); stock = Column(Integer, default=50)
    offer_percent = Column(Integer, default=0); offer_text = Column(String(160), default="")
class Order(Base):
    __tablename__ = "orders"
    id = Column(Integer, primary_key=True); user_id = Column(Integer); total_amount = Column(Float)
    status = Column(String(30), default="Placed"); address = Column(Text)
    payment_method = Column(String(20)); payment_status = Column(String(20)); created = Column(DateTime, default=dt.datetime.utcnow)
class OrderItem(Base):
    __tablename__ = "order_items"
    id = Column(Integer, primary_key=True); order_id = Column(Integer); product_id = Column(Integer)
    name = Column(String(100)); price = Column(Float); quantity = Column(Integer)
class Review(Base):
    __tablename__ = "reviews"
    id = Column(Integer, primary_key=True); user_id = Column(Integer); name = Column(String(100))
    rating = Column(Integer); comment = Column(Text)
class CustomCake(Base):
    __tablename__ = "custom_cakes"
    id = Column(Integer, primary_key=True); user_id = Column(Integer); details = Column(Text)
    status = Column(String(30), default="New"); created = Column(DateTime, default=dt.datetime.utcnow)

def hash_pw(pw, salt=None):
    salt = salt or secrets.token_hex(8)
    return salt + "$" + hashlib.pbkdf2_hmac("sha256", pw.encode(), salt.encode(), 100_000).hex()
def check_pw(pw, stored): return hash_pw(pw, stored.split("$")[0]) == stored

def db():
    s = Session()
    try: yield s
    finally: s.close()
def user(authorization: str = Header(None), s=Depends(db)):
    try:
        uid = jwt.decode(authorization.split()[1], SECRET, algorithms=["HS256"])["uid"]
        u = s.get(User, uid)
        if u: return u
    except Exception: pass
    raise HTTPException(401, "Please log in")
def admin(u=Depends(user)):
    if not u.is_admin: raise HTTPException(403, "Admins only")
    return u

app = FastAPI(title="Sweet Cravings API")

@app.on_event("startup")
def seed():
    Base.metadata.create_all(engine)
    # Add offer columns to databases created by earlier versions.
    if engine.dialect.name == "sqlite":
        with engine.begin() as conn:
            cols = {r[1] for r in conn.exec_driver_sql("PRAGMA table_info(products)").fetchall()}
            if "offer_percent" not in cols:
                conn.exec_driver_sql("ALTER TABLE products ADD COLUMN offer_percent INTEGER DEFAULT 0")
            if "offer_text" not in cols:
                conn.exec_driver_sql("ALTER TABLE products ADD COLUMN offer_text VARCHAR(160) DEFAULT ''")
    s = Session()
    if not s.query(User).first():
        s.add(User(name="Admin", email=ADMIN_EMAIL, password=hash_pw(ADMIN_PASSWORD), is_admin=True))
        for n, c, p, e, d in [
            ("Chocolate Cake","Cakes",550,"🍫","Rich, moist chocolate sponge."),("Vanilla Cake","Cakes",450,"🎂","Soft vanilla with buttercream."),
            ("Black Forest","Cakes",600,"🍒","Cherries, cream and chocolate."),("Chocolate Chip Cookies","Cookies",180,"🍪","Pack of 6."),
            ("Butter Cookies","Cookies",150,"🧈","Classic butter cookies."),("Milk Bread","Bread",60,"🍞","Soft sandwich loaf."),
            ("Brown Bread","Bread",70,"🥖","Whole-wheat loaf."),("Cream Pastry","Pastries",80,"🧁","Fresh cream pastry."),
            ("Red Velvet Pastry","Pastries",120,"❤️","Cream cheese frosting."),("Veg Puff","Snacks",35,"🥟","Flaky and spiced."),
            ("Pizza Slice","Snacks",90,"🍕","Cheesy, baked fresh."),("Cold Coffee","Beverages",120,"☕","Chilled and creamy."),
            ("Chocolate Milkshake","Beverages",140,"🥤","Thick and cold.")]:
            s.add(Product(name=n, category=c, price=p, emoji=e, description=d))
        s.commit()
    offers = {
        "Chocolate Cake": (15, "15% OFF"),
        "Vanilla Cake": (10, "10% OFF"),
        "Black Forest": (20, "20% OFF"),
        "Chocolate Chip Cookies": (10, "10% OFF"),
        "Butter Cookies": (10, "10% OFF"),
        "Milk Bread": (5, "5% OFF"),
        "Brown Bread": (10, "10% OFF"),
        "Cream Pastry": (15, "15% OFF"),
        "Red Velvet Pastry": (15, "15% OFF"),
        "Veg Puff": (10, "10% OFF"),
        "Pizza Slice": (10, "10% OFF"),
        "Cold Coffee": (15, "15% OFF"),
        "Chocolate Milkshake": (20, "20% OFF"),
    }
    for product in s.query(Product).all():
        if product.name in offers and not product.offer_text:
            product.offer_percent, product.offer_text = offers[product.name]
    s.commit()
    s.close()

class Reg(BaseModel): name: str = ""; email: str; password: str
class Item(BaseModel): product_id: int; qty: int
class OrderIn(BaseModel): items: List[Item]; address: str; payment_method: str = "cod"; coupon: str = ""
class ProductIn(BaseModel):
    name: str; category: str; price: float; description: str = ""; image: str = ""; emoji: str = "🍰"; stock: int = 50
    offer_percent: int = 0; offer_text: str = ""
class Status(BaseModel): status: str
class Rev(BaseModel): rating: int; comment: str
class Cake(BaseModel): flavour: str; size: str; design: str; message: str = ""; date: str

def row(o): return {c.name: getattr(o, c.name) for c in o.__table__.columns if c.name != "password"}
def token(u): return {"token": jwt.encode({"uid": u.id, "exp": dt.datetime.utcnow() + dt.timedelta(days=7)}, SECRET), "user": row(u)}
def order_out(s, o): return {**row(o), "items": [row(i) for i in s.query(OrderItem).filter_by(order_id=o.id)]}

@app.post("/api/register")
def register(r: Reg, s=Depends(db)):
    email = r.email.strip().lower()
    if s.query(User).filter_by(email=email).first(): raise HTTPException(400, "Email already registered")
    if len(r.password) < 6: raise HTTPException(400, "Password must be at least 6 characters")
    u = User(name=r.name.strip(), email=email, password=hash_pw(r.password)); s.add(u); s.commit()
    return token(u)
@app.post("/api/login")
def login(r: Reg, s=Depends(db)):
    u = s.query(User).filter_by(email=r.email.strip().lower()).first()
    if not u or not check_pw(r.password, u.password): raise HTTPException(401, "Wrong email or password")
    return token(u)

@app.get("/api/products")
def products(s=Depends(db)): return [row(p) for p in s.query(Product).all()]

@app.post("/api/orders")
def place_order(o: OrderIn, u=Depends(user), s=Depends(db)):
    total, lines = 0, []
    for it in o.items:
        p = s.get(Product, it.product_id)
        if not p or it.qty < 1 or p.stock < it.qty: raise HTTPException(400, f"Not available: {p.name if p else it.product_id}")
        sale_price = round(p.price * (1 - max(0, min(90, p.offer_percent or 0)) / 100), 2)
        p.stock -= it.qty; total += sale_price * it.qty; lines.append((p, it.qty, sale_price))
    if not lines: raise HTTPException(400, "Cart is empty")
    if o.coupon.upper() == "SWEET20": total = round(total * 0.8, 2)
    paid = "Paid (demo)" if o.payment_method == "online" else "Pay on delivery"  # replace with Razorpay/Stripe in production
    order = Order(user_id=u.id, total_amount=total, address=o.address, payment_method=o.payment_method, payment_status=paid)
    s.add(order); s.flush()
    for p, q, sale_price in lines: s.add(OrderItem(order_id=order.id, product_id=p.id, name=p.name, price=sale_price, quantity=q))
    s.commit()
    return order_out(s, order)
@app.get("/api/orders")
def my_orders(u=Depends(user), s=Depends(db)):
    return [order_out(s, o) for o in s.query(Order).filter_by(user_id=u.id).order_by(Order.id.desc())]

@app.get("/api/reviews")
def reviews(s=Depends(db)): return [row(r) for r in s.query(Review).order_by(Review.id.desc()).limit(12)]
@app.post("/api/reviews")
def add_review(r: Rev, u=Depends(user), s=Depends(db)):
    s.add(Review(user_id=u.id, name=u.name, rating=max(1, min(5, r.rating)), comment=r.comment)); s.commit(); return {"ok": True}
@app.post("/api/custom-cakes")
def custom_cake(c: Cake, u=Depends(user), s=Depends(db)):
    s.add(CustomCake(user_id=u.id, details=json.dumps(c.dict()))); s.commit(); return {"ok": True}

@app.get("/api/admin/orders")
def a_orders(a=Depends(admin), s=Depends(db)):
    return [{**order_out(s, o), "customer": (s.get(User, o.user_id).name)} for o in s.query(Order).order_by(Order.id.desc())]
@app.put("/api/admin/orders/{oid}")
def a_status(oid: int, st: Status, a=Depends(admin), s=Depends(db)):
    if st.status not in STATUSES: raise HTTPException(400, "Bad status")
    s.get(Order, oid).status = st.status; s.commit(); return {"ok": True}
@app.post("/api/admin/products")
def a_add(p: ProductIn, a=Depends(admin), s=Depends(db)):
    s.add(Product(**p.dict())); s.commit(); return {"ok": True}
@app.put("/api/admin/products/{pid}")
def a_edit(pid: int, p: ProductIn, a=Depends(admin), s=Depends(db)):
    for k, v in p.dict().items(): setattr(s.get(Product, pid), k, v)
    s.commit(); return {"ok": True}
@app.delete("/api/admin/products/{pid}")
def a_del(pid: int, a=Depends(admin), s=Depends(db)):
    s.delete(s.get(Product, pid)); s.commit(); return {"ok": True}
@app.post("/api/admin/upload")
def a_upload(file: UploadFile = File(...), a=Depends(admin)):
    ext = os.path.splitext(file.filename)[1].lower()
    if ext not in (".jpg", ".jpeg", ".png", ".webp"): raise HTTPException(400, "Images only")
    name = secrets.token_hex(6) + ext
    with open(UPLOAD_DIR / name, "wb") as f: f.write(file.file.read())
    return {"url": f"/uploads/{name}"}
@app.get("/api/admin/custom-cakes")
def a_cakes(a=Depends(admin), s=Depends(db)):
    return [{**row(c), "details": json.loads(c.details), "customer": s.get(User, c.user_id).name} for c in s.query(CustomCake).order_by(CustomCake.id.desc())]
@app.put("/api/admin/custom-cakes/{cid}")
def a_cake_status(cid: int, st: Status, a=Depends(admin), s=Depends(db)):
    s.get(CustomCake, cid).status = st.status; s.commit(); return {"ok": True}

app.mount("/", StaticFiles(directory=str(STATIC_DIR), html=True), name="static")
