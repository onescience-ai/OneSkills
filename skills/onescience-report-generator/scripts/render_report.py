"""Render supplied report content and tables without computing professional results."""

import argparse
import base64
import csv
import hashlib
import html
import io
import json
from pathlib import Path


RASTER_TYPES = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg",
                ".gif": "image/gif", ".webp": "image/webp"}


def digest(content):
    return hashlib.sha256(content).hexdigest()


def json_bytes(value):
    return (json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n").encode()


def plain(value):
    if value is None:
        return ""
    if isinstance(value, (dict, list)):
        raise ValueError("report text and table cells must be scalar values")
    return str(value)


def md(value):
    value = html.escape(plain(value), quote=False)
    for char in ("\\", "`", "*", "_", "[", "]", "|", "#", "!", "~"):
        value = value.replace(char, "\\" + char)
    return value.replace("\r\n", "\n").replace("\r", "\n").replace("\n", "<br>")


def unique(items, field):
    result = {}
    for item in items:
        identity = item[field]
        if not isinstance(identity, str) or not identity.strip() or identity in result:
            raise ValueError(f"empty or duplicate {field}")
        result[identity] = item
    return result


def render(request, artifact_root, output_dir, *, manifest=False):
    """Validate all inputs before creating an exclusive output directory."""
    root = Path(artifact_root).resolve(strict=True)
    output = Path(output_dir)
    title = request["title"]
    if not isinstance(title, str) or not title.strip():
        raise ValueError("title is required")
    formats = request.get("formats", ["markdown"])
    if not isinstance(formats, list) or not formats or len(formats) != len(set(formats)):
        raise ValueError("formats must be a nonempty unique list")
    if set(formats) - {"markdown", "html", "csv"}:
        raise ValueError("unsupported format; supported: markdown, html, csv")
    source_items = unique(request.get("sources", []), "id")
    tables = list(unique(request.get("tables", []), "id").values())
    if "csv" in formats and not tables:
        raise ValueError("CSV export requires supplied tables")
    sections = request.get("sections", [])
    figures = request.get("figures", [])
    needed_figures = {item["source_id"] for item in figures}
    if needed_figures - source_items.keys():
        raise ValueError("figure references an undeclared source")
    for item in [*sections, *tables]:
        if set(item.get("source_ids", [])) - source_items.keys():
            raise ValueError("content references an undeclared source")
    for table in tables:
        columns, rows = table["columns"], table["rows"]
        if not isinstance(columns, list) or not columns or not isinstance(rows, list):
            raise ValueError("table requires columns and rows")
        if any(not isinstance(row, list) or len(row) != len(columns) for row in rows):
            raise ValueError("table rows must match column count")
        for value in columns + [cell for row in rows for cell in row]:
            plain(value)

    gaps, sources, contents, assets = [], [], {}, {}
    for number, (identity, item) in enumerate(source_items.items(), 1):
        relative = Path(item["path"])
        path = (root / relative).resolve()
        if relative.is_absolute() or not path.is_relative_to(root):
            raise ValueError("source path escapes artifact root")
        record = {"id": identity, "path": str(relative), "label": item.get("label", identity),
                  "required": item.get("required", True), "status": "verified"}
        try:
            content = path.read_bytes()
            record["sha256"] = digest(content)
            if item.get("sha256") and item["sha256"] != record["sha256"]:
                raise ValueError(f"source hash mismatch: {identity}")
        except (OSError, ValueError) as error:
            if record["required"]:
                raise ValueError(f"required source unavailable: {identity}: {error}") from error
            record["status"] = "unavailable"
            record["reason"] = str(error)
            record["expected_sha256"] = item.get("sha256")
            gaps.append(f"来源 {identity} 缺失或指纹未通过核对。")
        else:
            contents[identity] = content
            if item.get("attach") or identity in needed_figures:
                # Source HTML/SVG are downloadable files, never executable inline content.
                suffix = path.suffix.lower()
                if not suffix[1:].isalnum():
                    suffix = ".bin"
                attachment = f"attachments/source_{number:03d}{suffix}"
                record["attachment"] = attachment
                assets[attachment] = content
        sources.append(record)
    source_map = {item["id"]: item for item in sources}

    markdown = [f"# {md(title)}", ""]
    body = [f"<h1>{html.escape(title)}</h1>"]
    for field, label in (("audience", "读者"), ("scope", "范围")):
        if request.get(field):
            markdown.extend((f"{label}：{md(request[field])}", ""))
            body.append(f"<p>{label}：{html.escape(plain(request[field]))}</p>")

    def cite(item):
        refs = item.get("source_ids", [])
        if refs:
            text = "来源：" + ", ".join(refs)
            markdown.extend((md(text), ""))
            body.append(f"<p class=source>{html.escape(text)}</p>")

    for item in sections:
        markdown.extend((f"## {md(item['title'])}", "", md(item.get("text", "")), ""))
        body.append(f"<h2>{html.escape(plain(item['title']))}</h2>"
                    f"<p>{html.escape(plain(item.get('text', ''))).replace(chr(10), '<br>')}</p>")
        cite(item)
    for number, table in enumerate(tables, 1):
        columns, rows = table["columns"], table["rows"]
        markdown.extend((f"## {md(table['title'])}", "", "| " + " | ".join(map(md, columns)) + " |",
                         "| " + " | ".join("---" for _ in columns) + " |"))
        markdown.extend("| " + " | ".join(map(md, row)) + " |" for row in rows)
        markdown.append("")
        body.append(f"<h2>{html.escape(plain(table['title']))}</h2><table><thead><tr>"
                    + "".join(f"<th>{html.escape(plain(col))}</th>" for col in columns)
                    + "</tr></thead><tbody>"
                    + "".join("<tr>" + "".join(f"<td>{html.escape(plain(cell))}</td>" for cell in row)
                              + "</tr>" for row in rows) + "</tbody></table>")
        cite(table)
        if "csv" in formats:
            stream = io.StringIO(newline="")
            writer = csv.writer(stream)
            writer.writerow([plain(value) for value in columns])
            writer.writerows([plain(value) for value in row] for row in rows)
            assets[f"table_{number:03d}.csv"] = stream.getvalue().encode("utf-8")

    for figure in figures:
        identity, caption = figure["source_id"], plain(figure["caption"])
        record = source_map[identity]
        attachment = record.get("attachment")
        mime = RASTER_TYPES.get(Path(record["path"]).suffix.lower())
        if attachment and mime:
            markdown.extend((f"![{md(caption)}]({attachment})", ""))
            uri = f"data:{mime};base64," + base64.b64encode(contents[identity]).decode()
            body.append(f'<figure><img src="{uri}" alt="{html.escape(caption, quote=True)}">'
                        f"<figcaption>{html.escape(caption)}（来源：{html.escape(identity)}）</figcaption></figure>")
        else:
            markdown.extend((md(caption) + f"（来源：{md(identity)}；见附件或资料缺口）", ""))
            body.append(f"<p>{html.escape(caption)}（来源：{html.escape(identity)}；见附件或资料缺口）</p>")
    limitations = request.get("limitations", []) + gaps
    if limitations:
        markdown.extend(("## 局限与资料缺口", ""))
        markdown.extend(f"- {md(item)}" for item in limitations)
        markdown.append("")
        body.append("<h2>局限与资料缺口</h2><ul>"
                    + "".join(f"<li>{html.escape(plain(item))}</li>" for item in limitations) + "</ul>")
    if sources:
        markdown.extend(("## 来源与附件", ""))
        body.append("<h2>来源与附件</h2><ul>")
        for source in sources:
            label = f"{source['id']}：{source['label']}（{source['status']}）"
            if source.get("attachment"):
                markdown.append(f"- [{md(label)}]({source['attachment']})")
                body.append(f'<li><a href="{source["attachment"]}">{html.escape(label)}</a></li>')
            else:
                markdown.append(f"- {md(label)}")
                body.append(f"<li>{html.escape(label)}</li>")
        markdown.append("")
        body.append("</ul>")
    if "markdown" in formats:
        assets["report.md"] = "\n".join(markdown).encode()
    if "html" in formats:
        document = ('<!doctype html><html lang="zh-CN"><meta charset="utf-8">'
                    '<meta name="viewport" content="width=device-width, initial-scale=1">'
                    f"<title>{html.escape(title)}</title><style>"
                    "body{max-width:1080px;margin:2em auto;padding:0 1em;font:16px/1.6 sans-serif}"
                    "table{border-collapse:collapse}td,th{border:1px solid #bbb;padding:.5em;white-space:pre-wrap}"
                    "img{max-width:100%}.source{color:#555}</style><body>" + "\n".join(body) + "</body></html>\n")
        assets["report.html"] = document.encode()
    # One report needs only its receipt. Bundles get a small portable file index.
    if manifest or len(assets) > 1:
        delivery = {"schema_version": 2,
                    "files": [{"path": name, "sha256": digest(content)} for name, content in sorted(assets.items())]}
        if sources:
            delivery["sources"] = [{key: value for key, value in source.items()
                                    if key in {"id", "path", "sha256", "attachment", "reason"}
                                    or key == "status" and value != "verified"} for source in sources]
        if limitations:
            delivery["limitations"] = limitations
        assets["report_manifest.json"] = json_bytes(delivery)
    output.mkdir(parents=True, exist_ok=False)
    for name, content in assets.items():
        destination = output / name
        destination.parent.mkdir(exist_ok=True)
        with destination.open("xb") as stream:
            stream.write(content)
    result = {"status": "partial" if gaps else "success",
              "artifacts": [{"path": str((output / name).resolve()), "sha256": digest(content)}
                            for name, content in sorted(assets.items())]}
    if gaps:
        result["missing"] = gaps
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--request", type=Path, required=True)
    parser.add_argument("--artifact-root", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--manifest", action="store_true", help="Also write a file index for a single report")
    args = parser.parse_args()
    try:
        result = render(json.loads(args.request.read_bytes()), args.artifact_root, args.output_dir,
                        manifest=args.manifest)
        print(json.dumps(result, ensure_ascii=False))
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.exit(2, f"invalid report request: {error}\n")


if __name__ == "__main__":
    main()
