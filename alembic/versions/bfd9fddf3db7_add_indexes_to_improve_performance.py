"""Add indexes to improve performance

Revision ID: bfd9fddf3db7
Revises: 17ed2c8c1088
Create Date: 2025-11-25 12:05:00.000000

"""
from alembic import op


# revision identifiers, used by Alembic.
revision = 'bfd9fddf3db7'
down_revision = '17ed2c8c1088'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Add indexes to improve query performance
    op.create_index('ix_search_queries_user_id', 'search_queries', ['user_id'])
    op.create_index('ix_search_queries_created_at', 'search_queries', ['created_at'])
    op.create_index('ix_user_search_results_user_id', 'user_search_results', ['user_id'])
    op.create_index('ix_user_search_results_search_query_id', 'user_search_results', ['search_query_id'])
    op.create_index('ix_user_search_results_vacancy_id', 'user_search_results', ['vacancy_id'])
    op.create_index('ix_users_created_at', 'users', ['created_at'])


def downgrade() -> None:
    # Remove the added indexes
    op.drop_index('ix_users_created_at', table_name='users')
    op.drop_index('ix_user_search_results_vacancy_id', table_name='user_search_results')
    op.drop_index('ix_user_search_results_search_query_id', table_name='user_search_results')
    op.drop_index('ix_user_search_results_user_id', table_name='user_search_results')
    op.drop_index('ix_search_queries_created_at', table_name='search_queries')
    op.drop_index('ix_search_queries_user_id', table_name='search_queries')