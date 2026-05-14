from sqlalchemy.orm import Session

from app.db.models import MasterProductCatalog, ProductAlias
from app.logger import get_logger

logger = get_logger(__name__)


class ProductNormalizer:
    """Resolve a normalized item name to a MasterProductCatalog entry."""

    def resolve_product(
        self, session: Session, normalized_item_name: str
    ) -> MasterProductCatalog | None:
        """Look up the canonical product by name or alias.

        Search order:
          1. Exact (case-insensitive) match on canonical_name
          2. Exact (case-insensitive) match on any alias_name

        Returns the MasterProductCatalog row, or None if not found.
        """
        if not normalized_item_name:
            return None

        name_lower = normalized_item_name.strip().lower()

        # 1. Match on canonical name
        product = (
            session.query(MasterProductCatalog)
            .filter(
                MasterProductCatalog.canonical_name.ilike(name_lower)
            )
            .first()
        )
        if product:
            return product

        # 2. Match on alias
        alias = (
            session.query(ProductAlias)
            .filter(ProductAlias.alias_name.ilike(name_lower))
            .first()
        )
        if alias:
            return alias.product

        logger.debug(
            f"[ProductNormalizer] No catalog match for '{normalized_item_name}'."
        )
        return None
