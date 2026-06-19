from fastapi import FastAPI, Depends, Form, HTTPException, status, Request, Response
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from datetime import datetime
import os

from database import Base, engine, get_db
from models import Inquiry, DealerEnquiry, User
from auth import create_token, verify_password, get_password_hash, get_current_user, RoleChecker

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

app = FastAPI(title="Nutrigo India Animal Feed - Corporate Portal")

# CORS Setup
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Ensure static directories exist
os.makedirs(os.path.join(BASE_DIR, "static"), exist_ok=True)
os.makedirs(os.path.join(BASE_DIR, "static", "images"), exist_ok=True)

# Mount Static Files (images, CSS)
app.mount("/static", StaticFiles(directory=os.path.join(BASE_DIR, "static")), name="static")

# Jinja2 Templates Directory
templates = Jinja2Templates(directory=os.path.join(BASE_DIR, "frontend"))

# Startup Database Initialization
@app.on_event("startup")
def startup_populate():
    Base.metadata.create_all(bind=engine)
    
    # Seed default admin user if not exists
    from database import SessionLocal
    with SessionLocal() as db:
        admin_exists = db.query(User).filter(User.email == "admin@nutrigo.com").first()
        if not admin_exists:
            admin_user = User(
                name="Nutrigo Admin",
                email="admin@nutrigo.com",
                password=get_password_hash("Nutrigo@12345"),
                role="admin"
            )
            db.add(admin_user)
            db.commit()
            print("Admin user admin@nutrigo.com seeded successfully.")


# ==========================================
# PUBLIC INQUIRY API ENDPOINTS
# ==========================================

@app.post("/api/inquiries")
def submit_inquiry(
    name: str = Form(...),
    mobile: str = Form(...),
    email: str = Form(None),
    city: str = Form(...),
    state: str = Form(...),
    farm_type: str = Form(...),
    product_interested: str = Form(...),
    quantity: str = Form(None),
    message: str = Form(None),
    db: Session = Depends(get_db)
):
    try:
        new_inquiry = Inquiry(
            name=name,
            mobile=mobile,
            email=email or "",
            city=city,
            state=state,
            farm_type=farm_type,
            product_interested=product_interested,
            quantity=quantity or "",
            message=message or "",
            status="Pending",
            created_at=datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        )
        db.add(new_inquiry)
        db.commit()
        return {"success": True, "message": "Inquiry submitted successfully"}
    except Exception as e:
        db.rollback()
        return JSONResponse(status_code=500, content={"success": False, "message": str(e)})


@app.post("/api/dealer-enquiries")
def submit_dealer_enquiry(
    business_name: str = Form(...),
    contact_person: str = Form(...),
    mobile: str = Form(...),
    email: str = Form(None),
    city: str = Form(...),
    state: str = Form(...),
    years_in_business: str = Form(None),
    distribution_area: str = Form(None),
    current_brands: str = Form(None),
    message: str = Form(None),
    db: Session = Depends(get_db)
):
    try:
        new_dealer = DealerEnquiry(
            business_name=business_name,
            contact_person=contact_person,
            mobile=mobile,
            email=email or "",
            city=city,
            state=state,
            years_in_business=years_in_business or "",
            distribution_area=distribution_area or "",
            current_brands=current_brands or "",
            message=message or "",
            status="Pending",
            created_at=datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        )
        db.add(new_dealer)
        db.commit()
        return {"success": True, "message": "Dealer application submitted successfully"}
    except Exception as e:
        db.rollback()
        return JSONResponse(status_code=500, content={"success": False, "message": str(e)})


# ==========================================
# ADMIN AUTHENTICATION API ROUTES
# ==========================================

@app.post("/api/admin/login")
def admin_login(
    response: Response,
    email: str = Form(...),
    password: str = Form(...),
    db: Session = Depends(get_db)
):
    user = db.query(User).filter(User.email == email, User.role == "admin").first()
    if not user or not verify_password(password, user.password):
        return JSONResponse(status_code=401, content={"success": False, "message": "Invalid Admin Email or Password"})
    
    token = create_token(user.email, user.role)
    
    # Set HTTP-only cookie for session validation
    response.set_cookie(
        key="access_token",
        value=f"Bearer {token}",
        httponly=True,
        max_age=86400,
        samesite="lax"
    )
    
    return {
        "success": True,
        "access_token": token,
        "name": user.name,
        "email": user.email,
        "role": user.role
    }

@app.post("/api/admin/logout")
def admin_logout(response: Response):
    response.delete_cookie("access_token")
    return {"success": True, "message": "Logged out successfully"}


# ==========================================
# SECURE ADMIN API ENDPOINTS (FOR LEADS MANAGEMENT)
# ==========================================

@app.get("/api/admin/stats")
def get_admin_stats(
    db: Session = Depends(get_db),
    current_user: User = Depends(RoleChecker(["admin"]))
):
    total_inq = db.query(Inquiry).count()
    pending_inq = db.query(Inquiry).filter(Inquiry.status == "Pending").count()
    contacted_inq = db.query(Inquiry).filter(Inquiry.status == "Contacted").count()
    
    total_dlr = db.query(DealerEnquiry).count()
    pending_dlr = db.query(DealerEnquiry).filter(DealerEnquiry.status == "Pending").count()

    return {
        "total_inquiries": total_inq,
        "pending_inquiries": pending_inq,
        "contacted_inquiries": contacted_inq,
        "total_dealers": total_dlr,
        "pending_dealers": pending_dlr
    }

@app.get("/api/admin/inquiries")
def list_inquiries(
    db: Session = Depends(get_db),
    current_user: User = Depends(RoleChecker(["admin"]))
):
    inquiries = db.query(Inquiry).order_by(Inquiry.id.desc()).all()
    return inquiries

@app.get("/api/admin/dealer-enquiries")
def list_dealer_enquiries(
    db: Session = Depends(get_db),
    current_user: User = Depends(RoleChecker(["admin"]))
):
    dealer_enquiries = db.query(DealerEnquiry).order_by(DealerEnquiry.id.desc()).all()
    return dealer_enquiries

@app.put("/api/admin/inquiries/{inquiry_id}/status")
def update_inquiry_status(
    inquiry_id: int, 
    status: str = Form(...), 
    db: Session = Depends(get_db),
    current_user: User = Depends(RoleChecker(["admin"]))
):
    inquiry = db.query(Inquiry).filter(Inquiry.id == inquiry_id).first()
    if not inquiry:
        raise HTTPException(status_code=404, detail="Inquiry not found")
    inquiry.status = status
    db.commit()
    return {"success": True, "message": "Inquiry status updated"}

@app.put("/api/admin/dealer-enquiries/{dealer_id}/status")
def update_dealer_status(
    dealer_id: int, 
    status: str = Form(...), 
    db: Session = Depends(get_db),
    current_user: User = Depends(RoleChecker(["admin"]))
):
    dealer = db.query(DealerEnquiry).filter(DealerEnquiry.id == dealer_id).first()
    if not dealer:
        raise HTTPException(status_code=404, detail="Dealer enquiry not found")
    dealer.status = status
    db.commit()
    return {"success": True, "message": "Dealer status updated"}

@app.post("/api/admin/inquiries/{inquiry_id}/delete")
def delete_inquiry(
    inquiry_id: int, 
    db: Session = Depends(get_db),
    current_user: User = Depends(RoleChecker(["admin"]))
):
    inquiry = db.query(Inquiry).filter(Inquiry.id == inquiry_id).first()
    if not inquiry:
        raise HTTPException(status_code=404, detail="Inquiry not found")
    db.delete(inquiry)
    db.commit()
    return {"success": True, "message": "Inquiry deleted"}

@app.post("/api/admin/dealer-enquiries/{dealer_id}/delete")
def delete_dealer(
    dealer_id: int, 
    db: Session = Depends(get_db),
    current_user: User = Depends(RoleChecker(["admin"]))
):
    dealer = db.query(DealerEnquiry).filter(DealerEnquiry.id == dealer_id).first()
    if not dealer:
        raise HTTPException(status_code=404, detail="Dealer enquiry not found")
    db.delete(dealer)
    db.commit()
    return {"success": True, "message": "Dealer enquiry deleted"}


# ==========================================
# PAGE ROUTING (HTML RENDERING)
# ==========================================

@app.get("/", response_class=HTMLResponse)
def home_page(request: Request):
    return templates.TemplateResponse(request=request, name="index.html")

@app.get("/products-page", response_class=HTMLResponse)
def products_page(request: Request):
    return templates.TemplateResponse(request=request, name="products.html")

@app.get("/customers-page", response_class=HTMLResponse)
def customers_page(request: Request):
    return templates.TemplateResponse(request=request, name="customers.html")

@app.get("/about-page", response_class=HTMLResponse)
def about_page(request: Request):
    return templates.TemplateResponse(request=request, name="about.html")

@app.get("/inquiry-page", response_class=HTMLResponse)
def inquiry_page(request: Request, product: str = None):
    return templates.TemplateResponse(
        request=request, 
        name="inquiry.html", 
        context={"product": product or ""}
    )

@app.get("/dealer-page", response_class=HTMLResponse)
def dealer_page(request: Request):
    return templates.TemplateResponse(request=request, name="dealer.html")

@app.get("/admin-login", response_class=HTMLResponse)
def admin_login_page(request: Request):
    return templates.TemplateResponse(request=request, name="login.html")

@app.get("/admin-dashboard", response_class=HTMLResponse)
def admin_dashboard(request: Request):
    # Verify cookie token to permit rendering the dashboard page directly
    token = request.cookies.get("access_token")
    if token and token.startswith("Bearer "):
        token = token.split(" ")[1]
        from auth import verify_token
        payload = verify_token(token)
        if payload and payload.get("role") == "admin":
            return templates.TemplateResponse(request=request, name="dashboard.html")
            
    # Redirect to admin login page if invalid or missing token
    return RedirectResponse(url="/admin-login", status_code=status.HTTP_303_SEE_OTHER)
