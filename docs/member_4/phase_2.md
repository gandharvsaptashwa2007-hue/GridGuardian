# Member 4 — Phase 2: Interactive County Risk Map

## 1. What Was Built
- **Interactive SVG Geospatial Choropleth (`apps/web/src/components/RiskMap.tsx`):**
  - High-performance, zero-dependency vector choropleth rendering all 10 Texas Gulf Coast pilot counties (Harris, Galveston, Brazoria, Fort Bend, Montgomery, Liberty, Chambers, Waller, Wharton, Matagorda).
  - Accurate spatial topological positioning aligned with coastal geography (Gulf of Mexico shoreline hint and county boundaries).
  - Real-time reactive fill styling dynamically tied to calibrated 3-hour outage probability and risk bands.
  - Hover tooltip displaying county name, FIPS code, customer count, probability, and data freshness.
  - Interactive selection handler syncing with the County Explainability Panel and Timeline.

## 2. Why It Is Needed
Spatial context is central to Research Gap G3. Hurricanes like Beryl approach from the Gulf, creating convective feeder bands and rapid pressure drops in adjacent counties before local wind speeds peak. An interactive map allows operators to visualize the spatial progression of risk across neighboring counties.

## 3. How It Works (Viva Defense Questions)
- **Q1: Why use an interactive SVG vector map instead of heavy map tiles like Google Maps or Leaflet?**
  - *Answer:* Vector SVG renders instantaneously with zero external network latency, zero API token costs, and 100% deterministic offline execution during field operations or power failures. It also provides crisp vector scaling and direct DOM event binding.
- **Q2: How does the map handle held-out geographic transfer counties?**
  - *Answer:* Wharton (`48481`) and Matagorda (`48321`) are geographically isolated from model training. The map displays their predictions generated strictly by transfer learning, enabling direct visual inspection of spatial generalization.
