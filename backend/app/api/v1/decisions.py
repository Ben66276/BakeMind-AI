
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy import text
from pydantic import BaseModel, Field

from app.core.database import get_db
from app.services.pricing_service import generate_pricing_recommendations
from app.services.replenishment_service import generate_replenishment_plans


router = APIRouter(
    prefix="/decisions",
    tags=["智能决策"]
)


# =========================
# 请求模型
# =========================

class PricingApprovalRequest(BaseModel):
    selected_price: float | None = Field(
        default=None,
        gt=0,
        description="最终采纳售价，不传则采用算法推荐价格"
    )


# =========================
# 定价建议生成
# =========================

@router.post("/pricing/generate")
def generate_pricing(db: Session = Depends(get_db)):
    try:
        return generate_pricing_recommendations(db)

    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="动态定价生成失败，请检查数据库"
        )

    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail=f"动态定价生成失败：{str(e)}"
        )


# =========================
# 智能补货计划生成
# =========================

@router.post("/replenishment/generate")
def generate_replenishment(db: Session = Depends(get_db)):
    try:
        return generate_replenishment_plans(db)

    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="智能补货计划生成失败，请检查数据库"
        )

    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail=f"智能补货计划生成失败：{str(e)}"
        )


# =========================
# 查询定价建议
# =========================

@router.get("/pricing")
def get_pricing_recommendations(db: Session = Depends(get_db)):

    sql = text("""
        SELECT
            pr.id,
            pr.recommendation_no,
            s.store_name,
            p.product_name,
            ib.batch_no,
            pr.original_price,
            pr.current_quantity,
            pr.days_to_expiry,
            pr.recommended_price,
            pr.expected_sales_quantity,
            pr.expected_revenue,
            pr.expected_profit,
            pr.decision_reason,
            pr.status,
            pr.selected_price
        FROM pricing_recommendation pr
        JOIN store s ON pr.store_id = s.id
        JOIN product p ON pr.product_id = p.id
        LEFT JOIN inventory_batch ib
            ON pr.inventory_batch_id = ib.id
        WHERE pr.enterprise_id = 1
        ORDER BY pr.id DESC
    """)

    rows = db.execute(sql).mappings().all()

    return {
        "total": len(rows),
        "recommendations": [dict(row) for row in rows]
    }


# =========================
# 查询智能补货计划
# =========================

@router.get("/replenishment")
def get_replenishment_plans(db: Session = Depends(get_db)):

    sql = text("""
        SELECT
            rp.id,
            rp.plan_no,
            s.store_name,
            p.product_name,
            rp.plan_date,
            rp.current_stock,
            rp.in_transit_stock,
            rp.predicted_demand,
            rp.safety_stock,
            rp.suggested_quantity,
            rp.suggested_purchase_cost,
            rp.forecast_days,
            rp.algorithm_version,
            rp.decision_reason,
            rp.status
        FROM replenishment_plan rp
        JOIN store s ON rp.store_id = s.id
        JOIN product p ON rp.product_id = p.id
        WHERE rp.enterprise_id = 1
        ORDER BY rp.id DESC
    """)

    rows = db.execute(sql).mappings().all()

    return {
        "total": len(rows),
        "plans": [dict(row) for row in rows]
    }


# =========================
# 采纳定价建议
# =========================

@router.post("/pricing/{recommendation_id}/approve")
def approve_pricing(
    recommendation_id: int,
    request: PricingApprovalRequest | None = None,
    db: Session = Depends(get_db)
):

    try:
        # 查询建议及商品成本
        sql = text("""
            SELECT
                pr.id,
                pr.recommended_price,
                pr.status,
                p.cost_price
            FROM pricing_recommendation pr
            JOIN product p ON pr.product_id = p.id
            WHERE pr.id = :recommendation_id
              AND pr.enterprise_id = 1
        """)

        recommendation = db.execute(
            sql,
            {"recommendation_id": recommendation_id}
        ).mappings().first()

        if not recommendation:
            raise HTTPException(
                status_code=404,
                detail="定价建议不存在"
            )

        if recommendation["status"] != 0:
            raise HTTPException(
                status_code=409,
                detail="该建议已经处理，不能重复操作"
            )

        # 默认采用算法推荐价格
        selected_price = (
            request.selected_price
            if request and request.selected_price is not None
            else recommendation["recommended_price"]
        )

        selected_price = float(selected_price)
        cost_price = float(recommendation["cost_price"])

        # 校验一：售价不能低于成本价
        if selected_price < cost_price:
            raise HTTPException(
                status_code=400,
                detail=f"采纳价格不能低于商品成本价 ¥{cost_price:.2f}"
            )

        # 校验二：售价必须来自算法生成的候选方案
        option_sql = text("""
            SELECT COUNT(*)
            FROM pricing_option
            WHERE recommendation_id = :recommendation_id
              AND candidate_price = :selected_price
        """)

        option_count = db.execute(
            option_sql,
            {
                "recommendation_id": recommendation_id,
                "selected_price": selected_price
            }
        ).scalar()

        if option_count == 0:
            raise HTTPException(
                status_code=400,
                detail="采纳价格不属于该建议的候选价格，请选择算法提供的方案"
            )

        # 条件更新，避免并发重复采纳
        update_sql = text("""
            UPDATE pricing_recommendation
            SET
                status = 1,
                selected_price = :selected_price
            WHERE id = :recommendation_id
              AND enterprise_id = 1
              AND status = 0
        """)

        result = db.execute(
            update_sql,
            {
                "selected_price": selected_price,
                "recommendation_id": recommendation_id
            }
        )

        if result.rowcount != 1:
            db.rollback()
            raise HTTPException(
                status_code=409,
                detail="建议状态已发生变化，请刷新后重试"
            )

        db.commit()

        return {
            "success": True,
            "message": "定价建议已采纳",
            "recommendation_id": recommendation_id,
            "status": 1,
            "selected_price": selected_price
        }

    except HTTPException:
        db.rollback()
        raise

    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail=f"采纳定价建议失败：{str(e)}"
        )


# =========================
# 拒绝定价建议
# =========================

@router.post("/pricing/{recommendation_id}/reject")
def reject_pricing(
    recommendation_id: int,
    db: Session = Depends(get_db)
):

    try:
        # 检查建议是否存在
        sql = text("""
            SELECT id, status
            FROM pricing_recommendation
            WHERE id = :recommendation_id
              AND enterprise_id = 1
        """)

        recommendation = db.execute(
            sql,
            {"recommendation_id": recommendation_id}
        ).mappings().first()

        if not recommendation:
            raise HTTPException(
                status_code=404,
                detail="定价建议不存在"
            )

        if recommendation["status"] != 0:
            raise HTTPException(
                status_code=409,
                detail="该建议已经处理，不能重复操作"
            )

        # 仅允许待处理建议更新为拒绝状态
        update_sql = text("""
            UPDATE pricing_recommendation
            SET status = 2
            WHERE id = :recommendation_id
              AND enterprise_id = 1
              AND status = 0
        """)

        result = db.execute(
            update_sql,
            {"recommendation_id": recommendation_id}
        )

        if result.rowcount != 1:
            db.rollback()
            raise HTTPException(
                status_code=409,
                detail="建议状态已发生变化，请刷新后重试"
            )

        db.commit()

        return {
            "success": True,
            "message": "定价建议已拒绝",
            "recommendation_id": recommendation_id,
            "status": 2
        }

    except HTTPException:
        db.rollback()
        raise

    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail=f"拒绝定价建议失败：{str(e)}"
        )


# =========================
# 采纳智能补货计划
# =========================

@router.post("/replenishment/{plan_id}/approve")
def approve_replenishment(
    plan_id: int,
    db: Session = Depends(get_db)
):
    try:
        # 检查补货计划是否存在
        sql = text("""
            SELECT id, status, suggested_quantity
            FROM replenishment_plan
            WHERE id = :plan_id
              AND enterprise_id = 1
        """)

        plan = db.execute(
            sql,
            {"plan_id": plan_id}
        ).mappings().first()

        if not plan:
            raise HTTPException(
                status_code=404,
                detail="补货计划不存在"
            )

        if plan["status"] != 0:
            raise HTTPException(
                status_code=409,
                detail="该补货计划已经处理，不能重复操作"
            )

        # 仅允许待处理计划更新为已采纳
        update_sql = text("""
            UPDATE replenishment_plan
            SET status = 1
            WHERE id = :plan_id
              AND enterprise_id = 1
              AND status = 0
        """)

        result = db.execute(
            update_sql,
            {"plan_id": plan_id}
        )

        if result.rowcount != 1:
            db.rollback()
            raise HTTPException(
                status_code=409,
                detail="补货计划状态已发生变化，请刷新后重试"
            )

        db.commit()

        return {
            "success": True,
            "message": "补货计划已采纳",
            "plan_id": plan_id,
            "status": 1,
            "suggested_quantity": float(plan["suggested_quantity"])
        }

    except HTTPException:
        db.rollback()
        raise

    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail=f"采纳补货计划失败：{str(e)}"
        )


# =========================
# 拒绝智能补货计划
# =========================

@router.post("/replenishment/{plan_id}/reject")
def reject_replenishment(
    plan_id: int,
    db: Session = Depends(get_db)
):
    try:
        # 检查补货计划是否存在
        sql = text("""
            SELECT id, status
            FROM replenishment_plan
            WHERE id = :plan_id
              AND enterprise_id = 1
        """)

        plan = db.execute(
            sql,
            {"plan_id": plan_id}
        ).mappings().first()

        if not plan:
            raise HTTPException(
                status_code=404,
                detail="补货计划不存在"
            )

        if plan["status"] != 0:
            raise HTTPException(
                status_code=409,
                detail="该补货计划已经处理，不能重复操作"
            )

        # 仅允许待处理计划更新为已拒绝
        update_sql = text("""
            UPDATE replenishment_plan
            SET status = 2
            WHERE id = :plan_id
              AND enterprise_id = 1
              AND status = 0
        """)

        result = db.execute(
            update_sql,
            {"plan_id": plan_id}
        )

        if result.rowcount != 1:
            db.rollback()
            raise HTTPException(
                status_code=409,
                detail="补货计划状态已发生变化，请刷新后重试"
            )

        db.commit()

        return {
            "success": True,
            "message": "补货计划已拒绝",
            "plan_id": plan_id,
            "status": 2
        }

    except HTTPException:
        db.rollback()
        raise

    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail=f"拒绝补货计划失败：{str(e)}"
        )