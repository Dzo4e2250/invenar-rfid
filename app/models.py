from pydantic import BaseModel, Field


class LoginRequest(BaseModel):
    email: str
    password: str


class SearchRequest(BaseModel):
    query: str = ""
    sifra_artikla: str = ""
    koda_artikla: str = ""
    velikost: str = ""
    rfid_suffix: str = ""


class ConfirmRequest(BaseModel):
    garment_id: int
    ocr_rfid: str = ""


class AddUnknownRequest(BaseModel):
    rfid_code: str = Field(..., min_length=1)
    article_num: str = ""
    article: str = ""
    size: str = ""
    person: str = ""


class UndoRequest(BaseModel):
    garment_id: int


class AddRfidToPersonRequest(BaseModel):
    rfid_code: str = Field(..., min_length=1)
    article_num: str = ""
    article: str = ""
    size: str = ""


class RegisterRequest(BaseModel):
    email: str
    password: str = Field(..., min_length=6)


class ChangePasswordRequest(BaseModel):
    old_password: str
    new_password: str = Field(..., min_length=6)


class CreateUserRequest(BaseModel):
    email: str
    password: str = Field(..., min_length=6)
    role: str = "user"


class ResetPasswordRequest(BaseModel):
    new_password: str = Field(..., min_length=6)


class EditGarmentRequest(BaseModel):
    rfid_code: str = ""
    article_num: str = ""
    size: str = ""


class BatchConfirmRequest(BaseModel):
    item_id: int
    garment_id: int = 0
    action: str = "confirm"
