"""Codes d'autorisation administrateur par action."""

AUTH_AVOIR = "AVOIR"
AUTH_CREDIT = "CREDIT"
AUTH_REMISE = "REMISE"
AUTH_ANNULATION_FACTURE = "ANNULATION_FACTURE"

AUTH_TYPES = (
    (AUTH_AVOIR, "Avoir"),
    (AUTH_CREDIT, "Crédit"),
    (AUTH_REMISE, "Remise"),
    (AUTH_ANNULATION_FACTURE, "Annulation de facture"),
)


def verify_authorization_code(cursor, code: str, authorization_type: str) -> bool:
    """Vérifie qu'un code actif appartient au type d'autorisation demandé."""
    if not code or authorization_type not in dict(AUTH_TYPES):
        return False

    cursor.execute(
        """
        SELECT 1
        FROM tb_codeautorisation
        WHERE TRIM(code) = %s
          AND type_autorisation = %s
          AND deleted = 0
        LIMIT 1
        """,
        (str(code).strip(), authorization_type),
    )
    return cursor.fetchone() is not None
