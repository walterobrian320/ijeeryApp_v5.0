BEGIN;

ALTER TABLE public.tb_codeautorisation
    ADD COLUMN IF NOT EXISTS type_autorisation character varying(30);

UPDATE public.tb_codeautorisation
SET type_autorisation = 'REMISE'
WHERE type_autorisation IS NULL;

ALTER TABLE public.tb_codeautorisation
    ALTER COLUMN type_autorisation SET NOT NULL;

CREATE UNIQUE INDEX IF NOT EXISTS uq_tb_codeautorisation_type_actif
    ON public.tb_codeautorisation (type_autorisation)
    WHERE deleted = 0;

UPDATE public.tb_codeautorisation
SET code = '0000'
WHERE type_autorisation = 'REMISE'
  AND code = '1230'
  AND deleted = 0;

INSERT INTO public.tb_codeautorisation (
    code, iduser, deleted, username, type_autorisation
)
SELECT
    '0000', u.iduser, 0, u.username, types.type_autorisation
FROM (
    VALUES
        ('AVOIR'),
        ('CREDIT'),
        ('REMISE'),
        ('ANNULATION_FACTURE')
) AS types(type_autorisation)
CROSS JOIN LATERAL (
    SELECT iduser, username
    FROM public.tb_users
    ORDER BY iduser
    LIMIT 1
) AS u
ON CONFLICT (type_autorisation) WHERE deleted = 0 DO NOTHING;

COMMIT;
