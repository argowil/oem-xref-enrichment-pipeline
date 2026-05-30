# Project Overview

## Repository Name
OEM Cross-Reference Enrichment Pipeline

## Purpose
Build a reliable cross-reference dataset by extracting OEM part numbers from noisy electrical product descriptions.

## Inputs
- `data/input/Cross_Reference_Bestand_Artikelen.xlsx`
- `data/input/Cross_Reference_Bestand_Gevalideerd.xlsx`

## Core Outputs
- V2 analysis workbook
- V2 extended workbook with source attribution
- V3 workbook merged with no-account web enrichment

## Confidence Model
- `Hoog`: validated source or strong manufacturer-specific pattern
- `Medium`: plausible match from generic rules or public-source enrichment
- `Laag`: weak pattern-only match or unresolved

## Engineering Principles
- Deterministic extraction order for repeatability
- Explicit exclusion list for known false-positive standards
- Source traceability for each enriched value
- Separation of core pipeline and optional external enrichment
