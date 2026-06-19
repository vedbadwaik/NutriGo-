from sqlalchemy import Column, Integer, String, Text
from database import Base

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    email = Column(String, unique=True, index=True, nullable=False)
    password = Column(String, nullable=False)
    role = Column(String, nullable=False, default="admin") # "admin"


class Inquiry(Base):
    __tablename__ = "inquiries"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    mobile = Column(String, nullable=False)
    email = Column(String, nullable=True)
    city = Column(String, nullable=False)
    state = Column(String, nullable=False)
    farm_type = Column(String, nullable=False)
    product_interested = Column(String, nullable=False)
    quantity = Column(String, nullable=True)
    message = Column(Text, nullable=True)
    status = Column(String, nullable=False, default="Pending")  # Pending, Contacted, Completed
    created_at = Column(String, nullable=False)


class DealerEnquiry(Base):
    __tablename__ = "dealer_enquiries"

    id = Column(Integer, primary_key=True, index=True)
    business_name = Column(String, nullable=False)
    contact_person = Column(String, nullable=False)
    mobile = Column(String, nullable=False)
    email = Column(String, nullable=True)
    city = Column(String, nullable=False)
    state = Column(String, nullable=False)
    years_in_business = Column(String, nullable=True)
    distribution_area = Column(String, nullable=True)
    current_brands = Column(String, nullable=True)
    message = Column(Text, nullable=True)
    status = Column(String, nullable=False, default="Pending")  # Pending, Approved, Declined
    created_at = Column(String, nullable=False)
