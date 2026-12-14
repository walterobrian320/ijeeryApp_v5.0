from pathlib import Path

from pages.db_helper import connect_page_db


MIGRATION_PATH = Path(__file__).resolve().parents[1] / "sql" / "migration_code_autorisation_types.sql"


def main() -> None:
    connection = connect_page_db()
    try:
        with connection.cursor() as cursor:
            cursor.execute(MIGRATION_PATH.read_text(encoding="utf-8"))
            cursor.execute(
                """
                SELECT column_name
                FROM information_schema.columns
                WHERE table_schema = 'public'
                  AND table_name = 'tb_codeautorisation'
                  AND column_name = 'type_autorisation'
                """
            )
            if cursor.fetchone() is None:
                raise RuntimeError("La colonne type_autorisation n'a pas été créée.")
            cursor.execute(
                """
                SELECT type_autorisation, code
                FROM tb_codeautorisation
                WHERE deleted = 0
                  AND type_autorisation IN (
                      'AVOIR', 'CREDIT', 'REMISE', 'ANNULATION_FACTURE'
                  )
                ORDER BY type_autorisation
                """
            )
            codes = cursor.fetchall()
        connection.commit()
        print("Migration des codes d'autorisation appliquée avec succès.")
        print(codes)
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


if __name__ == "__main__":
    main()
