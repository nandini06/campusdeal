"""Private buyer preferences."""
import sqlalchemy as sa
from alembic import op

revision = "0003_buyer"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "buyer_preferences",
        sa.Column("user_id", sa.Uuid(), sa.ForeignKey("users.id", ondelete="CASCADE"),
                  primary_key=True),
        sa.Column("constraints", sa.JSON(), nullable=False),
    )


def downgrade():
    op.drop_table("buyer_preferences")
