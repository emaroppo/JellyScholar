from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Iterable, List, Optional

import re
import xml.etree.ElementTree as ET


@dataclass
class OpfMetadata:
    doi: str
    title: str
    creators: List[str]
    publisher: Optional[str]
    date: Optional[str]
    language: Optional[str]
    subjects: List[str]
    description: Optional[str]
    container_title: Optional[str]


def _strip_tags(text: str) -> str:
    return re.sub(r"<[^>]+>", "", text or "").strip()


def _text(node: ET.Element, value: Optional[str]) -> None:
    if value:
        node.text = value


def build_opf(metadata: OpfMetadata) -> str:
    ET.register_namespace("dc", "http://purl.org/dc/elements/1.1/")
    ET.register_namespace("opf", "http://www.idpf.org/2007/opf")

    package = ET.Element(
        "package",
        {
            "xmlns:opf": "http://www.idpf.org/2007/opf",
            "unique-identifier": "doi",
            "version": "3.0",
        },
    )

    metadata_el = ET.SubElement(package, "metadata", {"xmlns:dc": "http://purl.org/dc/elements/1.1/"})

    identifier = ET.SubElement(metadata_el, "dc:identifier", {"id": "doi"})
    _text(identifier, f"doi:{metadata.doi}")

    title = ET.SubElement(metadata_el, "dc:title")
    _text(title, metadata.title)

    for creator in metadata.creators:
        creator_el = ET.SubElement(metadata_el, "dc:creator")
        _text(creator_el, creator)

    if metadata.publisher:
        publisher = ET.SubElement(metadata_el, "dc:publisher")
        _text(publisher, metadata.publisher)

    if metadata.date:
        date_el = ET.SubElement(metadata_el, "dc:date")
        _text(date_el, metadata.date)

    if metadata.language:
        language_el = ET.SubElement(metadata_el, "dc:language")
        _text(language_el, metadata.language)

    for subject in metadata.subjects:
        subject_el = ET.SubElement(metadata_el, "dc:subject")
        _text(subject_el, subject)

    if metadata.container_title:
        relation_el = ET.SubElement(metadata_el, "dc:relation")
        _text(relation_el, metadata.container_title)

    if metadata.description:
        description_el = ET.SubElement(metadata_el, "dc:description")
        _text(description_el, _strip_tags(metadata.description))

    meta_ts = ET.SubElement(metadata_el, "meta", {"name": "calibre:timestamp"})
    _text(meta_ts, datetime.utcnow().isoformat(timespec="seconds") + "Z")

    tree = ET.ElementTree(package)
    xml_bytes = ET.tostring(tree.getroot(), encoding="utf-8", xml_declaration=True)
    return xml_bytes.decode("utf-8")
