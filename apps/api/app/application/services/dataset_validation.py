import hashlib
import io
from dataclasses import dataclass, field

import pandas as pd


@dataclass
class DatasetValidationResult:
    is_valid: bool
    row_count: int
    column_count: int
    checksum_sha256: str
    schema: dict
    report: dict
    errors: list[str] = field(default_factory=list)


def validate_csv_bytes(raw_bytes: bytes) -> DatasetValidationResult:
    """Parse and validate a CSV file's bytes. Real pandas parsing — no mocked results."""

    checksum = hashlib.sha256(raw_bytes).hexdigest()
    errors: list[str] = []
    warnings: list[str] = []

    if len(raw_bytes) == 0:
        errors.append("Arquivo vazio.")
        return DatasetValidationResult(
            is_valid=False,
            row_count=0,
            column_count=0,
            checksum_sha256=checksum,
            schema={},
            report={"errors": errors, "warnings": warnings},
            errors=errors,
        )

    try:
        df = pd.read_csv(io.BytesIO(raw_bytes))
    except Exception as exc:  # noqa: BLE001 — surfaced to the caller as a validation error
        errors.append(f"Falha ao interpretar CSV: {exc}")
        return DatasetValidationResult(
            is_valid=False,
            row_count=0,
            column_count=0,
            checksum_sha256=checksum,
            schema={},
            report={"errors": errors, "warnings": warnings},
            errors=errors,
        )

    if df.shape[0] == 0:
        errors.append("O dataset não contém linhas.")
    if df.shape[1] == 0:
        errors.append("O dataset não contém colunas.")

    duplicate_columns = df.columns[df.columns.duplicated()].tolist()
    if duplicate_columns:
        errors.append(f"Colunas duplicadas: {duplicate_columns}")

    columns_report = []
    for column in df.columns:
        series = df[column]
        null_count = int(series.isna().sum())
        columns_report.append(
            {
                "name": str(column),
                "dtype": str(series.dtype),
                "null_count": null_count,
                "null_percentage": round(null_count / len(series) * 100, 2) if len(series) else 0.0,
            }
        )
        if null_count == len(series) and len(series) > 0:
            warnings.append(f"Coluna '{column}' está inteiramente vazia.")

    duplicate_rows = int(df.duplicated().sum())
    if duplicate_rows > 0:
        warnings.append(f"{duplicate_rows} linha(s) duplicada(s).")

    schema = {"columns": columns_report}
    report = {
        "row_count": int(df.shape[0]),
        "column_count": int(df.shape[1]),
        "duplicate_rows": duplicate_rows,
        "columns": columns_report,
        "errors": errors,
        "warnings": warnings,
    }

    return DatasetValidationResult(
        is_valid=len(errors) == 0,
        row_count=int(df.shape[0]),
        column_count=int(df.shape[1]),
        checksum_sha256=checksum,
        schema=schema,
        report=report,
        errors=errors,
    )
