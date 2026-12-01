"""Public restaurant directory for customers: names, branches and menu item names only.
Recipe and allergen records stay private and are only used inside an analysis."""

from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy import select

from app.api.deps import DB, CurrentUser
from app.core.geo import bounding_box, haversine_km
from app.models import Branch, MenuItem, MenuItemStatus, Restaurant

router = APIRouter(prefix="/public/restaurants", tags=["restaurants (customer)"])


class PublicBranch(BaseModel):
    id: int
    name: str
    city: str
    address: str
    # Only when the customer shared their position AND the restaurant has set the branch's location.
    distance_km: float | None = None


class PublicRestaurant(BaseModel):
    id: int
    name: str
    cuisine: str
    branches: list[PublicBranch]
    nearest_km: float | None = None  # distance to the nearest branch with a known location


class PublicMenuItem(BaseModel):
    id: int
    name: str
    category: str
    description: str


@router.get("", response_model=list[PublicRestaurant])
def search_restaurants(
    _: CurrentUser, db: DB, q: str = "", limit: Annotated[int, Query(ge=1, le=100)] = 20
) -> list[PublicRestaurant]:
    stmt = select(Restaurant).where(Restaurant.is_active.is_(True))
    if q.strip():
        stmt = stmt.where(Restaurant.name.ilike(f"%{q.strip()}%"))
    out = []
    for r in db.scalars(stmt.order_by(Restaurant.name).limit(limit)).all():
        branches = [
            PublicBranch(id=b.id, name=b.name, city=b.city, address=b.address) for b in r.branches if b.is_active
        ]
        if branches:
            out.append(PublicRestaurant(id=r.id, name=r.name, cuisine=r.cuisine, branches=branches))
    return out


class NearbySearch(BaseModel):
    """The customer's position travels in the request body, never in a URL: URLs end up in access logs."""

    q: str = Field(default="", max_length=100)
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    radius_km: float = Field(default=25, gt=0, le=200)
    limit: int = Field(default=20, ge=1, le=100)


@router.post("/search", response_model=list[PublicRestaurant])
def search_nearby(data: NearbySearch, _: CurrentUser, db: DB) -> list[PublicRestaurant]:
    """Restaurants with a branch within `radius_km` of the customer, nearest first, optionally filtered by
    name. Same-named restaurants are told apart by distance. The position is used for this request only:
    it is not stored, logged or added to any assessment."""
    min_lat, max_lat, min_lon, max_lon = bounding_box(data.latitude, data.longitude, data.radius_km)
    stmt = (
        select(Branch)
        .join(Restaurant, Restaurant.id == Branch.restaurant_id)
        .where(Restaurant.is_active.is_(True), Branch.is_active.is_(True),
               Branch.latitude.is_not(None), Branch.longitude.is_not(None),
               Branch.latitude.between(min_lat, max_lat), Branch.longitude.between(min_lon, max_lon))
    )
    if data.q.strip():
        stmt = stmt.where(Restaurant.name.ilike(f"%{data.q.strip()}%"))
    by_restaurant: dict[int, list[PublicBranch]] = {}
    restaurants: dict[int, Restaurant] = {}
    for b in db.scalars(stmt).all():
        d = haversine_km(data.latitude, data.longitude, b.latitude, b.longitude)
        if d > data.radius_km:
            continue
        restaurants[b.restaurant_id] = b.restaurant
        by_restaurant.setdefault(b.restaurant_id, []).append(
            PublicBranch(id=b.id, name=b.name, city=b.city, address=b.address, distance_km=round(d, 2)))
    out = []
    for rid, branches in by_restaurant.items():
        branches.sort(key=lambda x: x.distance_km or 0)
        r = restaurants[rid]
        out.append(PublicRestaurant(id=r.id, name=r.name, cuisine=r.cuisine, branches=branches,
                                    nearest_km=branches[0].distance_km))
    out.sort(key=lambda r: (r.nearest_km or 0, r.name))
    return out[: data.limit]


@router.get("/{restaurant_id}/branches/{branch_id}/menu", response_model=list[PublicMenuItem])
def branch_menu(restaurant_id: int, branch_id: int, _: CurrentUser, db: DB) -> list[PublicMenuItem]:
    branch = db.get(Branch, branch_id)
    if branch is None or branch.restaurant_id != restaurant_id or not branch.is_active or not branch.restaurant.is_active:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Branch not found.")
    items = db.scalars(
        select(MenuItem)
        .where(MenuItem.branch_id == branch_id, MenuItem.status == MenuItemStatus.available)
        .order_by(MenuItem.category, MenuItem.name)
    ).all()
    return [PublicMenuItem(id=i.id, name=i.name, category=i.category, description=i.description) for i in items]
