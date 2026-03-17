import logging
from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse

from app.database import db_query, db_execute, hash_password, verify_password
from app.models import ChangePasswordRequest, CreateUserRequest, ResetPasswordRequest

logger = logging.getLogger(__name__)

router = APIRouter()


def _require_admin(request: Request):
    """Return error response if user is not admin, else None."""
    if not hasattr(request.state, 'user') or request.state.user.get("role") != "admin":
        return JSONResponse(status_code=403, content={"success": False, "error": "Samo admin lahko izvede to operacijo"})
    return None


# ============================================================
# ALL USERS: Change own password
# ============================================================

@router.post("/change-password")
async def change_password(data: ChangePasswordRequest, request: Request):
    user = request.state.user
    try:
        rows = db_query(
            "SELECT id, password_hash FROM rfid_scanner.app_users WHERE id = %s",
            (user["user_id"],)
        )
        if not rows:
            return JSONResponse(status_code=404, content={"success": False, "error": "Uporabnik ne obstaja"})

        if not verify_password(data.old_password, rows[0]["password_hash"]):
            return JSONResponse(status_code=400, content={"success": False, "error": "Napacno staro geslo"})

        new_hash = hash_password(data.new_password)
        db_execute(
            "UPDATE rfid_scanner.app_users SET password_hash = %s WHERE id = %s",
            (new_hash, user["user_id"])
        )
        logger.info("User %s changed their password", user["email"])
        return {"success": True, "message": "Geslo uspesno spremenjeno"}
    except Exception:
        logger.exception("Change password error")
        return JSONResponse(status_code=500, content={"success": False, "error": "Napaka pri spreminjanju gesla"})


# ============================================================
# ADMIN ONLY: User management
# ============================================================

@router.get("/admin/users")
async def list_users(request: Request):
    admin_err = _require_admin(request)
    if admin_err:
        return admin_err
    try:
        rows = db_query(
            "SELECT id, email, COALESCE(role, 'user') as role, created_at FROM rfid_scanner.app_users ORDER BY id"
        )
        users = []
        for r in (rows or []):
            users.append({
                "id": r["id"],
                "email": r["email"],
                "role": r["role"],
                "created_at": r["created_at"].isoformat() if r["created_at"] else None,
            })
        return {"success": True, "users": users}
    except Exception:
        logger.exception("List users error")
        return JSONResponse(status_code=500, content={"success": False, "error": "Napaka pri pridobivanju uporabnikov"})


@router.post("/admin/users")
async def create_user(data: CreateUserRequest, request: Request):
    admin_err = _require_admin(request)
    if admin_err:
        return admin_err
    try:
        email = data.email.strip().lower()
        if not email:
            return JSONResponse(status_code=400, content={"success": False, "error": "E-posta je obvezna"})

        existing = db_query("SELECT id FROM rfid_scanner.app_users WHERE LOWER(email) = %s", (email,))
        if existing:
            return JSONResponse(status_code=409, content={"success": False, "error": "Uporabnik s to e-posto ze obstaja"})

        role = data.role if data.role in ("admin", "user") else "user"
        new_hash = hash_password(data.password)
        result = db_execute(
            "INSERT INTO rfid_scanner.app_users (email, password_hash, role) VALUES (%s, %s, %s) RETURNING id, email, role",
            (email, new_hash, role)
        )
        logger.info("Admin %s created user %s (role=%s)", request.state.user["email"], email, role)
        return {"success": True, "user": {"id": result["id"], "email": result["email"], "role": result["role"]}}
    except Exception:
        logger.exception("Create user error")
        return JSONResponse(status_code=500, content={"success": False, "error": "Napaka pri ustvarjanju uporabnika"})


@router.delete("/admin/users/{user_id}")
async def delete_user(user_id: int, request: Request):
    admin_err = _require_admin(request)
    if admin_err:
        return admin_err
    try:
        # Prevent self-deletion
        if user_id == request.state.user["user_id"]:
            return JSONResponse(status_code=400, content={"success": False, "error": "Ne morete izbrisati sami sebe"})

        # Delete sessions first, then user
        db_execute("DELETE FROM rfid_scanner.sessions WHERE user_id = %s", (user_id,))
        db_execute("DELETE FROM rfid_scanner.app_users WHERE id = %s", (user_id,))
        logger.info("Admin %s deleted user id=%s", request.state.user["email"], user_id)
        return {"success": True, "message": "Uporabnik izbrisan"}
    except Exception:
        logger.exception("Delete user error")
        return JSONResponse(status_code=500, content={"success": False, "error": "Napaka pri brisanju uporabnika"})


@router.post("/admin/users/{user_id}/reset-password")
async def reset_user_password(user_id: int, data: ResetPasswordRequest, request: Request):
    admin_err = _require_admin(request)
    if admin_err:
        return admin_err
    try:
        existing = db_query("SELECT id, email FROM rfid_scanner.app_users WHERE id = %s", (user_id,))
        if not existing:
            return JSONResponse(status_code=404, content={"success": False, "error": "Uporabnik ne obstaja"})

        new_hash = hash_password(data.new_password)
        db_execute(
            "UPDATE rfid_scanner.app_users SET password_hash = %s WHERE id = %s",
            (new_hash, user_id)
        )
        logger.info("Admin %s reset password for user %s", request.state.user["email"], existing[0]["email"])
        return {"success": True, "message": "Geslo ponastavljeno"}
    except Exception:
        logger.exception("Reset password error")
        return JSONResponse(status_code=500, content={"success": False, "error": "Napaka pri ponastavitvi gesla"})
