from tortoise import fields
from tortoise.models import Model


class Message(Model):
    id = fields.IntField(pk=True)
    account = fields.ForeignKeyField(
        "models.Account", related_name="messages", on_delete=fields.CASCADE
    )

    folder = fields.CharField(max_length=255, default="INBOX", index=True)
    uid = fields.IntField(index=True)

    subject = fields.CharField(max_length=998, default="")
    sender = fields.CharField(max_length=320, default="")
    recipients = fields.TextField(default="")

    snippet = fields.TextField(default="")
    body_plain = fields.TextField(default="")
    body_html = fields.TextField(default="")

    is_read = fields.BooleanField(default=False)
    is_flagged = fields.BooleanField(default=False)

    received_at = fields.DatetimeField(null=True, index=True)
    created_at = fields.DatetimeField(auto_now_add=True)

    class Meta:
        table = "messages"
        unique_together = (("account", "folder", "uid"),)

    def __str__(self) -> str:
        return f"<Message {self.id} {self.subject!r}>"
