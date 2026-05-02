from tortoise import fields
from tortoise.models import Model


class Account(Model):
    id = fields.IntField(pk=True)
    email = fields.CharField(max_length=320, unique=True)
    display_name = fields.CharField(max_length=200, default="")

    imap_host = fields.CharField(max_length=255, default="")
    imap_port = fields.IntField(default=993)
    smtp_host = fields.CharField(max_length=255, default="")
    smtp_port = fields.IntField(default=465)

    created_at = fields.DatetimeField(auto_now_add=True)
    updated_at = fields.DatetimeField(auto_now=True)

    class Meta:
        table = "accounts"

    def __str__(self) -> str:
        return self.email
