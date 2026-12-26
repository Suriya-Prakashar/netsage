"""Baseline tables. Safe on databases already made by create_all."""
import sqlalchemy as sa
from alembic import op
from pgvector.sqlalchemy import Vector

revision = "0001"
down_revision = None


def pk():
    return sa.Column("id", sa.Integer, primary_key=True)


def fk(name, target):
    return sa.Column(name, sa.Integer, sa.ForeignKey(target, ondelete="CASCADE"), nullable=False)


def col(name, type_, nullable=False, **kw):
    return sa.Column(name, type_, nullable=nullable, **kw)


def now(name="created_at"):
    return col(name, sa.DateTime(timezone=True), server_default=sa.func.now())


def table(name, *columns):
    op.create_table(name, pk(), *columns, if_not_exists=True)


def upgrade():
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")
    table("users", col("email", sa.String(254), unique=True), col("password_hash", sa.String(255)),
          col("role", sa.String(20)), now())
    table("documents", col("title", sa.String(300)), col("source_url", sa.Text),
          col("content_hash", sa.String(64), unique=True), now("ingested_at"))
    table("chunks", fk("document_id", "documents.id"), col("content", sa.Text),
          col("embedding", Vector(768), True))
    table("conversations", fk("user_id", "users.id"), col("title", sa.String(200)), now())
    table("messages", fk("conversation_id", "conversations.id"), col("role", sa.String(20)),
          col("content", sa.Text), col("sources", sa.JSON, True), now())
    table("agent_runs", fk("message_id", "messages.id"), col("agent_name", sa.String(50)),
          col("status", sa.String(20)), col("latency_ms", sa.Integer, True),
          col("tokens", sa.Integer, True), col("error", sa.Text, True))
    for name, column in [("chunks", "document_id"), ("conversations", "user_id"),
                         ("messages", "conversation_id"), ("agent_runs", "message_id")]:
        op.create_index(f"ix_{name}_{column}", name, [column], if_not_exists=True)
    op.execute("CREATE INDEX IF NOT EXISTS ix_chunks_embedding ON chunks "
               "USING hnsw (embedding vector_cosine_ops)")


def downgrade():
    for name in ["agent_runs", "messages", "conversations", "chunks", "documents", "users"]:
        op.drop_table(name)
