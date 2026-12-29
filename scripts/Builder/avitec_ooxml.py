#!/usr/bin/env python3
"""OOXML helpers for the pristine AVITEC Word template.

A DOCX file is an OPC ZIP package.  This module treats the official template
as the source of truth for styles, numbering, section geometry, headers, and
sample content prototypes.  It intentionally does not rebuild a DOCX by
re-zipping loose XML files: python-docx owns package creation while lxml is
used for package analysis and for OOXML operations that python-docx does not
expose directly.
"""
from __future__ import annotations

import hashlib
import posixpath
import zipfile
from pathlib import Path
from typing import Any

from lxml import etree

W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
R_NS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
W14_NS = "http://schemas.microsoft.com/office/word/2010/wordml"
PKG_REL_NS = "http://schemas.openxmlformats.org/package/2006/relationships"
CT_NS = "http://schemas.openxmlformats.org/package/2006/content-types"

NS = {
    "w": W_NS,
    "r": R_NS,
    "w14": W14_NS,
    "pr": PKG_REL_NS,
    "ct": CT_NS,
}

TEMPLATE_SHA256 = "9d540bd02c2eea55d04b9776ffbc611aa189d8e4fa52b1419f694eb1c1d6e942"
TEMPLATE_BYTES = 894262


def sha256_file(path: Path) -> str:
    """Return the SHA-256 digest of *path*."""
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def package_parts(path: Path) -> list[str]:
    """Return package part names in archive order."""
    with zipfile.ZipFile(path) as archive:
        return archive.namelist()


def extract_package(path: Path, destination: Path) -> list[str]:
    """Safely extract a DOCX package for read-only inspection."""
    destination = destination.resolve()
    destination.mkdir(parents=True, exist_ok=True)
    extracted: list[str] = []
    with zipfile.ZipFile(path) as archive:
        for member in archive.infolist():
            target = (destination / member.filename).resolve()
            try:
                target.relative_to(destination)
            except ValueError as exc:
                raise ValueError(f"unsafe package member: {member.filename}") from exc
            archive.extract(member, destination)
            extracted.append(member.filename)
    return extracted


def _xml_part(archive: zipfile.ZipFile, part: str) -> etree._Element:
    return etree.fromstring(archive.read(part))


def _local_name(tag: str) -> str:
    return etree.QName(tag).localname


def _element_fingerprint(element: etree._Element) -> tuple[Any, ...]:
    """Return a namespace-safe, order-preserving semantic XML fingerprint."""
    attributes = tuple(sorted(
        (etree.QName(name).namespace or "", etree.QName(name).localname, value)
        for name, value in element.attrib.items()
    ))
    text = element.text.strip() if element.text else ""
    children = tuple(
        _element_fingerprint(child)
        for child in element
        if not isinstance(child, etree._Comment)
    )
    return (_local_name(element.tag), attributes, text, children)


def style_fingerprints(path: Path) -> dict[str, tuple[Any, ...]]:
    """Return semantic fingerprints for all styles in ``word/styles.xml``."""
    with zipfile.ZipFile(path) as archive:
        root = _xml_part(archive, "word/styles.xml")
    result: dict[str, tuple[Any, ...]] = {}
    for style in root.xpath("//w:style", namespaces=NS):
        style_id = style.get(f"{{{W_NS}}}styleId")
        if style_id:
            result[style_id] = _element_fingerprint(style)
    return result


def numbering_fingerprint(path: Path) -> tuple[Any, ...]:
    """Return a semantic fingerprint for ``word/numbering.xml``."""
    with zipfile.ZipFile(path) as archive:
        root = _xml_part(archive, "word/numbering.xml")
    return _element_fingerprint(root)


def section_geometry(path: Path) -> list[dict[str, str | bool]]:
    """Return section page geometry and header/footer references."""
    with zipfile.ZipFile(path) as archive:
        root = _xml_part(archive, "word/document.xml")
    sections: list[dict[str, str | bool]] = []
    for section in root.xpath("//w:sectPr", namespaces=NS):
        data: dict[str, str | bool] = {}
        for tag in ("pgSz", "pgMar", "pgNumType", "cols", "titlePg", "docGrid"):
            node = section.find(f"w:{tag}", NS)
            if node is None:
                continue
            data[tag] = {
                etree.QName(name).localname: value
                for name, value in node.attrib.items()
            }
        data["headers"] = [
            {
                "type": node.get(f"{{{W_NS}}}type", "default"),
                "rid": node.get(f"{{{R_NS}}}id", ""),
            }
            for node in section.findall("w:headerReference", NS)
        ]
        data["footers"] = [
            {
                "type": node.get(f"{{{W_NS}}}type", "default"),
                "rid": node.get(f"{{{R_NS}}}id", ""),
            }
            for node in section.findall("w:footerReference", NS)
        ]
        sections.append(data)
    return sections


def style_summary(path: Path) -> list[dict[str, Any]]:
    """Return a compact, human-readable style inventory."""
    with zipfile.ZipFile(path) as archive:
        root = _xml_part(archive, "word/styles.xml")

    def value(parent: etree._Element | None, tag: str, attr: str = "val") -> str:
        if parent is None:
            return ""
        node = parent.find(f"w:{tag}", NS)
        return node.get(f"{{{W_NS}}}{attr}", "") if node is not None else ""

    result: list[dict[str, Any]] = []
    for style in root.xpath("//w:style", namespaces=NS):
        ppr = style.find("w:pPr", NS)
        rpr = style.find("w:rPr", NS)
        numpr = ppr.find("w:numPr", NS) if ppr is not None else None
        num_id = ""
        ilvl = ""
        if numpr is not None:
            num_id = value(numpr, "numId")
            ilvl = value(numpr, "ilvl")
        fonts = rpr.find("w:rFonts", NS) if rpr is not None else None
        font = ""
        if fonts is not None:
            font = fonts.get(f"{{{W_NS}}}ascii", "") or fonts.get(
                f"{{{W_NS}}}asciiTheme", "")
        result.append({
            "id": style.get(f"{{{W_NS}}}styleId", ""),
            "name": value(style, "name"),
            "type": style.get(f"{{{W_NS}}}type", ""),
            "based_on": value(style, "basedOn"),
            "next": value(style, "next"),
            "font": font,
            "size_half_points": value(rpr, "sz"),
            "bold": rpr is not None and rpr.find("w:b", NS) is not None,
            "italic": rpr is not None and rpr.find("w:i", NS) is not None,
            "alignment": value(ppr, "jc"),
            "num_id": num_id,
            "ilvl": ilvl,
        })
    return result


def _relationship_source(rels_part: str) -> str:
    if rels_part == "_rels/.rels":
        return ""
    directory, filename = posixpath.split(rels_part)
    parent = posixpath.dirname(directory)
    if not filename.endswith(".rels"):
        raise ValueError(f"invalid relationship part name: {rels_part}")
    return posixpath.join(parent, filename[:-5])


def _resolve_target(source_part: str, target: str) -> str:
    if not source_part:
        base = ""
    else:
        base = posixpath.dirname(source_part)
    return posixpath.normpath(posixpath.join(base, target.lstrip("/")))


def validate_package(path: Path) -> list[str]:
    """Validate ZIP integrity, XML well-formedness, relationships, and paraIds."""
    errors: list[str] = []
    names = set()
    try:
        with zipfile.ZipFile(path) as archive:
            bad_member = archive.testzip()
            if bad_member:
                errors.append(f"CRC failure: {bad_member}")
            for info in archive.infolist():
                if info.filename in names:
                    errors.append(f"duplicate package part: {info.filename}")
                names.add(info.filename)

            for name in sorted(names):
                if not name.endswith((".xml", ".rels")):
                    continue
                try:
                    etree.fromstring(archive.read(name))
                except etree.XMLSyntaxError as exc:
                    errors.append(f"malformed XML {name}: {exc}")

            for rels_part in sorted(name for name in names if name.endswith(".rels")):
                try:
                    root = _xml_part(archive, rels_part)
                except etree.XMLSyntaxError:
                    continue
                source_part = _relationship_source(rels_part)
                for relation in root.findall(f"{{{PKG_REL_NS}}}Relationship"):
                    if relation.get("TargetMode") == "External":
                        continue
                    target = relation.get("Target", "")
                    resolved = _resolve_target(source_part, target)
                    if resolved not in names:
                        errors.append(
                            f"missing relationship target: {rels_part} -> {target} "
                            f"({resolved})"
                        )

            para_ids: dict[str, str] = {}
            for name in sorted(names):
                if not name.endswith(".xml"):
                    continue
                try:
                    root = _xml_part(archive, name)
                except etree.XMLSyntaxError:
                    continue
                for element in root.iter():
                    para_id = element.get(f"{{{W14_NS}}}paraId")
                    if not para_id:
                        continue
                    if para_id in para_ids:
                        errors.append(
                            f"duplicate paraId {para_id}: {para_ids[para_id]} and {name}"
                        )
                    para_ids[para_id] = name
                    try:
                        if int(para_id, 16) >= 0x80000000:
                            errors.append(f"invalid high-bit paraId {para_id} in {name}")
                    except ValueError:
                        errors.append(f"invalid paraId {para_id} in {name}")
    except zipfile.BadZipFile as exc:
        errors.append(f"invalid DOCX ZIP package: {exc}")
    return errors
