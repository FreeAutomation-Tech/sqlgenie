import re
import json


KEYWORDS = {
    "SELECT", "FROM", "WHERE", "AND", "OR", "NOT", "IN", "IS", "NULL",
    "AS", "ON", "JOIN", "LEFT", "RIGHT", "INNER", "OUTER", "FULL",
    "CROSS", "GROUP", "BY", "ORDER", "ASC", "DESC", "HAVING", "LIMIT",
    "OFFSET", "UNION", "ALL", "DISTINCT", "INSERT", "INTO", "VALUES",
    "UPDATE", "SET", "DELETE", "CREATE", "TABLE", "DROP", "ALTER",
    "INDEX", "VIEW", "COUNT", "SUM", "AVG", "MIN", "MAX", "BETWEEN",
    "LIKE", "EXISTS", "CASE", "WHEN", "THEN", "ELSE", "END", "WITH",
    "RECURSIVE", "CAST", "COALESCE", "NULLIF",
}


def format_sql(sql):
    sql = sql.strip().rstrip(";") + ";"

    for kw in sorted(KEYWORDS, key=len, reverse=True):
        pattern = re.compile(rf"\b{re.escape(kw)}\b", re.IGNORECASE)
        sql = pattern.sub(kw, sql)

    indent_level = 0
    lines = []
    for part in re.split(r"(\b(?:SELECT|FROM|WHERE|AND|OR|ORDER BY|GROUP BY|HAVING|LIMIT|OFFSET|UNION|ON|JOIN|LEFT JOIN|RIGHT JOIN|INNER JOIN|OUTER JOIN|FULL JOIN|CROSS JOIN|SET|VALUES|INSERT INTO|UPDATE|DELETE FROM|CREATE TABLE|ALTER TABLE|DROP TABLE)\b)", sql, flags=re.IGNORECASE):
        part = part.strip()
        if not part:
            continue
        upper = part.upper()
        if upper in {"SELECT", "FROM", "WHERE", "ORDER BY", "GROUP BY", "HAVING", "LIMIT", "OFFSET", "UNION", "SET", "VALUES", "INSERT INTO", "UPDATE", "DELETE FROM", "CREATE TABLE", "ALTER TABLE", "DROP TABLE"}:
            lines.append(f"{'  ' * indent_level}{part}")
            indent_level = 1
        elif upper in {"AND", "OR", "ON"}:
            lines.append(f"{'  ' * (indent_level + 1)}{part}")
        elif upper in {"LEFT JOIN", "RIGHT JOIN", "INNER JOIN", "OUTER JOIN", "FULL JOIN", "CROSS JOIN", "JOIN"}:
            lines.append(f"{'  ' * indent_level}{part}")
        else:
            lines.append(f"{'  ' * (indent_level + 1)}{part}")

    return "\n".join(lines)


def explain_sql(sql):
    sql_upper = sql.upper().strip()

    parts = {"action": "query", "target": "", "table": "", "conditions": []}

    if sql_upper.startswith("SELECT"):
        parts["action"] = "SELECT"

        from_match = re.search(r"FROM\s+(\w+)", sql, re.IGNORECASE)
        if from_match:
            parts["table"] = from_match.group(1)

        select_match = re.search(r"SELECT\s+(.*?)\s+FROM", sql, re.IGNORECASE | re.DOTALL)
        if select_match:
            parts["target"] = select_match.group(1).strip()

    elif sql_upper.startswith("INSERT"):
        parts["action"] = "INSERT"
        match = re.search(r"INSERT\s+INTO\s+(\w+)", sql, re.IGNORECASE)
        if match:
            parts["table"] = match.group(1)

    elif sql_upper.startswith("UPDATE"):
        parts["action"] = "UPDATE"
        match = re.search(r"UPDATE\s+(\w+)", sql, re.IGNORECASE)
        if match:
            parts["table"] = match.group(1)

    elif sql_upper.startswith("DELETE"):
        parts["action"] = "DELETE"
        match = re.search(r"FROM\s+(\w+)", sql, re.IGNORECASE)
        if match:
            parts["table"] = match.group(1)

    where_match = re.search(r"WHERE\s+(.+)", sql, re.IGNORECASE | re.DOTALL)
    if where_match:
        where_clause = where_match.group(1).strip()
        if "ORDER BY" in where_clause.upper():
            where_clause = where_clause[:where_clause.upper().index("ORDER BY")].strip()
        if "LIMIT" in where_clause.upper():
            where_clause = where_clause[:where_clause.upper().index("LIMIT")].strip()
        parts["conditions"] = re.split(r"\s+AND\s+|\s+OR\s+", where_clause, flags=re.IGNORECASE)

    lines = [f"This query {parts['action'].lower()}s"]
    if parts["target"] and parts["target"] != "*":
        lines[0] += f" {parts['target']}"
    if parts["table"]:
        lines[0] += f" from '{parts['table']}'"
    if parts["conditions"]:
        lines.append(f"It filters records where: {'; '.join(c.strip() for c in parts['conditions'])}")
    limit_match = re.search(r"LIMIT\s+(\d+)", sql, re.IGNORECASE)
    if limit_match:
        lines.append(f"It limits results to {limit_match.group(1)} row(s).")
    order_match = re.search(r"ORDER\s+BY\s+(.+?)(?:\s+(ASC|DESC))?(?:\s|$)", sql, re.IGNORECASE)
    if order_match:
        direction = order_match.group(2) or "ASC"
        lines.append(f"Results are ordered by {order_match.group(1).strip()} ({direction}).")

    return " ".join(lines)


def format_output(data, fmt="table"):
    if fmt == "json":
        return json.dumps(data, indent=2)

    if fmt == "csv":
        if not data:
            return ""
        if isinstance(data, dict):
            data = [data]
        if not data:
            return ""
        headers = list(data[0].keys())
        lines = [",".join(headers)]
        for row in data:
            lines.append(",".join(str(row.get(h, "")) for h in headers))
        return "\n".join(lines)

    if fmt == "table":
        if not data:
            return "(empty)"
        if isinstance(data, dict):
            data = [data]
        if not data:
            return "(empty)"
        headers = list(data[0].keys())
        col_widths = [len(h) for h in headers]
        for row in data:
            for i, h in enumerate(headers):
                col_widths[i] = max(col_widths[i], len(str(row.get(h, ""))))
        sep = "+" + "+".join("-" * (w + 2) for w in col_widths) + "+"
        header_row = "| " + " | ".join(h.ljust(col_widths[i]) for i, h in enumerate(headers)) + " |"
        lines = [sep, header_row, sep]
        for row in data:
            lines.append("| " + " | ".join(str(row.get(h, "")).ljust(col_widths[i]) for i, h in enumerate(headers)) + " |")
        lines.append(sep)
        return "\n".join(lines)

    return str(data)
