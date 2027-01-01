"""Create seller-owned listings and bounded product images."""

import sqlalchemy as sa
from alembic import op

revision = "0003_listing"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "listings",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("seller_id", sa.Uuid(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("title", sa.String(120), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("category", sa.String(30), nullable=False),
        sa.Column("condition", sa.String(20), nullable=False),
        sa.Column("asking_price_cents", sa.Integer(), nullable=False),
        sa.Column("minimum_price_cents", sa.Integer(), nullable=False),
        sa.Column("fulfillment_options", sa.JSON(), nullable=False),
        sa.Column("availability", sa.JSON(), nullable=False),
        sa.Column("instructions", sa.Text(), nullable=False),
        sa.Column("image_urls", sa.JSON(), nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.CheckConstraint(
            "asking_price_cents BETWEEN 0 AND 100000000", name="ck_listing_asking_price"
        ),
        sa.CheckConstraint(
            "minimum_price_cents >= 0 AND minimum_price_cents <= asking_price_cents",
            name="ck_listing_minimum_price",
        ),
        sa.CheckConstraint(
            "status IN ('ACTIVE', 'RESERVED', 'SOLD', 'DELETED')", name="ck_listing_status"
        ),
    )
    for column in ("seller_id", "category", "status"):
        op.create_index(f"ix_listings_{column}", "listings", [column])
    op.create_table(
        "listing_images",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column(
            "listing_id",
            sa.Uuid(),
            sa.ForeignKey("listings.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("data", sa.LargeBinary(), nullable=False),
    )
    op.create_index("ix_listing_images_listing_id", "listing_images", ["listing_id"])


def downgrade():
    op.drop_table("listing_images")
    op.drop_table("listings")
