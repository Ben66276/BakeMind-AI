
from datetime import date
from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.services.analytics_service import (
    get_overview,
    get_store_analytics,
    get_product_analytics,
    get_inventory_analytics,
)

router = APIRouter(
    prefix="/analytics",
    tags=["经营分析"]
)


@router.get("/overview")
def overview(
    start_date: Optional[date] = Query(None, description="开始日期"),
    end_date: Optional[date] = Query(None, description="结束日期"),
    db: Session = Depends(get_db)
):
    """企业经营总览"""
    return get_overview(db, start_date, end_date)


@router.get("/stores")
def stores(
    start_date: Optional[date] = Query(None),
    end_date: Optional[date] = Query(None),
    db: Session = Depends(get_db)
):
    """门店经营对比"""
    return get_store_analytics(db, start_date, end_date)


@router.get("/products")
def products(
    start_date: Optional[date] = Query(None),
    end_date: Optional[date] = Query(None),
    db: Session = Depends(get_db)
):
    """商品经营排行"""
    return get_product_analytics(db, start_date, end_date)


@router.get("/inventory")
def inventory(
    db: Session = Depends(get_db)
):
    """库存与损耗分析"""
    return get_inventory_analytics(db)
