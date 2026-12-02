# Integration Mapping Guide

This guide illustrates how external applications such as farm registries, GIS apps, and traceability systems can map their data to the COSA Agricultural Data Exchange Reference. The workflows illustrate the proposed integration design, and the Python example uses a local instance of the reference node.

## 1. Integration Philosophy

You can keep your internal database schema and map records at the point of exchange.

A participating application only needs to:
1. **Understand** the relevant Semantic Core resources (Person, Enterprise, Site, Lot, Claim).
2. **Map** its internal objects to those resources when communicating with the reference API.
3. **Respect** the exchange model's identifiers (UUIDs) when transmitting data.

## 2. Platform Archetypes & Mapping Workflows

### A. Farmer Registry / Cooperative App
**Goal**: Sync farmer and farm data to a reference node.
* **Internal Concept**: `Farmer` or `Member`
  * **Semantic Core Mapping**: `Person` (role: farmer)
* **Internal Concept**: `Cooperative Group`
  * **Semantic Core Mapping**: `Enterprise` (type: cooperative)
* **Internal Concept**: `Farm Plot`
  * **Semantic Core Mapping**: `Site` (type: plot)
* **Required Scopes**: `people:read`, `people:create`, `enterprises:read`, `sites:create`

### B. Farm Mapping / Drone App
**Goal**: Provide high-accuracy plot geometries for EUDR compliance.
* **Workflow**: 
  1. App reads existing Sites from the reference node (`sites:read`).
  2. App collects drone/GPS polygon.
  3. App calls the Domain Operation `POST /v2/sites/{site_id}:updateGeometry`.
* **Required Scopes**: `sites:read`, `sites:update_geometry`

### C. Traceability System (Chain of Custody)
**Goal**: Track product movement and transformation.
* **Internal Concept**: `Batch`, `Shipment`, `Silo`
  * **Semantic Core Mapping**: `Lot`
* **Workflow (Transformation)**: 
  When a wet mill processes 5 batches of cherries into 1 batch of parchment, the traceability system calls `POST /v2/lots:merge` or `POST /v2/events/{event_id}:recordTransformation` on the reference node.
* **Required Scopes**: `lots:read`, `lots:create`, `lots:transform`, `lineage:create`

### D. Certification Body
**Goal**: Issue or verify compliance certificates.
* **Internal Concept**: `Audit Finding`, `Certificate`
  * **Semantic Core Mapping**: `Claim` (type: certification) + `Evidence`
* **Workflow**:
  1. Call `POST /v2/claims` to issue a new certification claim against a Site or Enterprise.
  2. Upload the certificate PDF and call `POST /v2/evidence` to link it.
* **Required Scopes**: `claims:read`, `claims:create`, `claims:verify`, `evidence:create`

## 3. Example Client Integration (Python)

This example uses `httpx` to register a farmer and a plot against a locally running [reference node](../diasca-node/README.md).

```python
import httpx
import uuid

API_BASE = "http://localhost:8080/v2"
HEADERS = {"Authorization": "Bearer your_oauth_token"}

# 1. Register the Farmer
person_data = {
    "name": "Kofi Mensah",
    "role": "farmer",
    "created_by_system": "coop_registry_v1",
    "authority_type": "cooperative_registry"
}
resp = httpx.post(f"{API_BASE}/people", json=person_data, headers=HEADERS)
person_id = resp.json()["person_id"]

# 2. Register the Plot
site_data = {
    "name": "Mensah Plot 1",
    "type": "plot",
    "owner_person_id": person_id,
    "country": "CI",
    "size": 2.4,
    "geometry": {
        "type": "Polygon",
        "coordinates": [[[-6.44, 6.84], [-6.43, 6.84], [-6.43, 6.83], [-6.44, 6.84]]]
    }
}
httpx.post(f"{API_BASE}/sites", json=site_data, headers=HEADERS)
```
