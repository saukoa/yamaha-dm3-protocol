#!/usr/bin/env python3
"""
Yamaha DM3 MMIX address table generator.
Parses mms_Mixing.xml from extracted firmware and outputs the full MMIX
parameter address table as Markdown (default) or CSV.

Usage:
  python3 generate-mmix-addresses.py mms_Mixing.xml
  python3 generate-mmix-addresses.py mms_Mixing.xml --csv

The MMIX address triple [a, b, c] maps to:
  a = top-level collection index (0-based)
  b = direct sub-collection index within that collection (0-based)
  c = parameter index within that sub-collection (0-based)

Nested sub-collections (e.g. PEQ/Bank/HPF) are flagged but not addressed —
the 3-tuple scheme only reaches one level of sub-collection depth.
"""

import sys
import xml.etree.ElementTree as ET
import argparse


def direct_children(node, tag):
    return [c for c in node if c.tag == tag]


def param_range(p):
    mn = p.findtext('minimum', '')
    mx = p.findtext('maximum', '')
    if mn and mx:
        return f'{mn} to {mx}'
    elif mx:
        return f'max {mx}'
    return ''


def param_unit(p):
    unit = p.findtext('unit', '')
    scaling = p.findtext('scaling', '')
    if unit and scaling:
        return f'{unit}×{scaling}'
    return unit


def generate(xml_path, fmt='markdown'):
    tree = ET.parse(xml_path)
    root = tree.getroot()
    fn_name = root.get('name', 'Unknown')
    fn_colls = root.get('collections', '?')
    fn_params = root.get('parameters', '?')

    rows = []

    top_collections = direct_children(root.find('collections'), 'collection')
    for a, top_coll in enumerate(top_collections):
        top_name = top_coll.get('name', '?')
        top_array = int(top_coll.get('arraysize', 1))

        sub_colls = direct_children(top_coll, 'collection')
        for b, sub_coll in enumerate(sub_colls):
            sub_name = sub_coll.get('name', '?')
            sub_array = int(sub_coll.get('arraysize', 1))

            # Direct parameters in this sub-collection
            params = direct_children(sub_coll, 'parameter')
            for c, p in enumerate(params):
                p_name = p.get('name', '?')
                p_type = p.get('type', '?')
                p_range = param_range(p)
                p_default = p.findtext('default', '')
                p_unit = param_unit(p)
                path = f'{top_name}[0–{top_array-1}] / {sub_name}[0–{sub_array-1}] / {p_name}'
                rows.append({
                    'addr': f'[{a}, {b}, {c}]',
                    'path': path,
                    'type': p_type,
                    'range': p_range,
                    'default': p_default,
                    'unit': p_unit,
                    'nested': False,
                })

            # Nested sub-collections — flag but don't address
            nested = direct_children(sub_coll, 'collection')
            if nested and not params:
                rows.append({
                    'addr': f'[{a}, {b}, ?]',
                    'path': f'{top_name} / {sub_name} / (nested: {", ".join(n.get("name","?") for n in nested)})',
                    'type': '—',
                    'range': '—',
                    'default': '—',
                    'unit': '—',
                    'nested': True,
                })

    if fmt == 'csv':
        import csv
        writer = csv.writer(sys.stdout)
        writer.writerow(['Address', 'Path', 'Type', 'Range', 'Default', 'Unit'])
        for r in rows:
            if not r['nested']:
                writer.writerow([r['addr'], r['path'], r['type'], r['range'], r['default'], r['unit']])
    else:
        print(f'# MMIX Parameter Address Table — {fn_name}')
        print(f'')
        print(f'Generated from `mms_Mixing.xml` ({fn_colls} collections, {fn_params} parameters).')
        print(f'')
        print(f'Address format: `[collection, sub_collection, parameter]` (all 0-based)')
        print(f'')
        print(f'| Address | Path | Type | Range | Default | Unit |')
        print(f'|---|---|---|---|---|---|')
        for r in rows:
            if r['nested']:
                print(f'| `{r["addr"]}` | _{r["path"]}_ | — | — | — | — |')
            else:
                print(f'| `{r["addr"]}` | `{r["path"]}` | `{r["type"]}` | {r["range"]} | {r["default"]} | {r["unit"]} |')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Generate MMIX address table from mms_Mixing.xml')
    parser.add_argument('xml', help='Path to mms_Mixing.xml')
    parser.add_argument('--csv', action='store_true', help='Output CSV instead of Markdown')
    args = parser.parse_args()
    generate(args.xml, fmt='csv' if args.csv else 'markdown')
