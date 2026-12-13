#!/usr/bin/env python3
"""Simple PDF page and text operations."""

import argparse
from contextlib import ExitStack
from pathlib import Path
import sys

import pymupdf


DEFAULT_FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"


def pages_argument(parser):
    parser.add_argument("--pages", type=int, nargs="+", required=True,
                        help="1-based page numbers")


def make_parser():
    parser = argparse.ArgumentParser(description="Edit PDF pages and text")
    commands = parser.add_subparsers(dest="command", required=True)

    insert = commands.add_parser("insert", help="insert pages from another PDF")
    insert.add_argument("input")
    insert.add_argument("source")
    insert.add_argument("output")
    insert.add_argument("--before", type=int, help="insert before this page (default: append)")

    for name in ("extract", "delete"):
        command = commands.add_parser(name, help=f"{name} pages")
        command.add_argument("input")
        command.add_argument("output")
        pages_argument(command)

    add = commands.add_parser("add-text", help="add text at a page position")
    add.add_argument("input")
    add.add_argument("output")
    add.add_argument("--page", type=int, required=True)
    add.add_argument("--x", type=float, required=True)
    add.add_argument("--y", type=float, required=True, help="baseline from the top in points")
    add.add_argument("--text", required=True)
    add.add_argument("--size", type=float, default=11)
    add.add_argument("--font", default=DEFAULT_FONT)

    replace = commands.add_parser("replace-text", help="replace or remove matching text")
    replace.add_argument("input")
    replace.add_argument("output")
    replace.add_argument("--page", type=int, required=True)
    replace.add_argument("--find", required=True)
    replace.add_argument("--text", required=True, help="replacement; use an empty string to remove")
    replace.add_argument("--font", default=DEFAULT_FONT)
    return parser


def open_pdf(stack, path):
    document = stack.enter_context(pymupdf.open(path))
    if not document.is_pdf or document.needs_pass:
        raise ValueError(f"Not an unencrypted PDF: {path}")
    return document


def page_indices(numbers, count):
    if any(number < 1 or number > count for number in numbers):
        raise ValueError(f"Page numbers must be between 1 and {count}")
    if len(set(numbers)) != len(numbers):
        raise ValueError("Page numbers must not be repeated")
    return [number - 1 for number in numbers]


def edit(args):
    output = Path(args.output)
    if output.exists():
        raise ValueError("Output already exists; choose a new output file")

    with ExitStack() as stack:
        doc = open_pdf(stack, args.input)
        if args.command == "insert":
            source = open_pdf(stack, args.source)
            before = args.before if args.before is not None else len(doc) + 1
            if before < 1 or before > len(doc) + 1:
                raise ValueError(f"--before must be between 1 and {len(doc) + 1}")
            doc.insert_pdf(source, start_at=before - 1)
        elif args.command == "extract":
            indices = page_indices(args.pages, len(doc))
            result = stack.enter_context(pymupdf.open())
            for index in indices:
                result.insert_pdf(doc, from_page=index, to_page=index)
            doc = result
        elif args.command == "delete":
            indices = page_indices(args.pages, len(doc))
            if len(indices) == len(doc):
                raise ValueError("Cannot delete every page")
            doc.delete_pages(indices)
        elif args.command == "add-text":
            page = doc[page_indices([args.page], len(doc))[0]]
            if args.size <= 0 or not (0 <= args.x <= page.rect.width and 0 <= args.y <= page.rect.height):
                raise ValueError("Text position or size is invalid")
            page.insert_font(fontname="editfont", fontfile=args.font)
            page.insert_text((args.x, args.y), args.text, fontname="editfont", fontsize=args.size)
        elif args.command == "replace-text":
            page = doc[page_indices([args.page], len(doc))[0]]
            if not args.find:
                raise ValueError("Search text must not be empty")
            matches = page.search_for(args.find)
            if not matches:
                raise ValueError("Search text was not found")
            for rect in matches:
                page.add_redact_annot(rect, fill=False)
            page.apply_redactions(images=0, graphics=0)
            if args.text:
                page.insert_font(fontname="editfont", fontfile=args.font)
                for rect in matches:
                    size = min(11, rect.height * 0.6)
                    if page.insert_textbox(rect, args.text, fontname="editfont", fontsize=size) < 0:
                        raise ValueError("Replacement does not fit in the original text area")
        doc.save(str(output), garbage=4, deflate=True)


def main(argv=None):
    parser = make_parser()
    args = parser.parse_args(argv)
    try:
        edit(args)
    except (ValueError, RuntimeError, OSError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
