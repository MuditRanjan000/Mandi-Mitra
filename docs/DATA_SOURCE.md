# Data Source

- **Source**: data.gov.in Agmarknet API
- **Resource ID**: `9ef84268-d588-465a-a308-a864a43d0070`
- **Known Limitations**: Occasional reporting delays per mandi. The pipeline explicitly handles this by tagging data as `STALE` or `INSUFFICIENT` rather than assuming freshness.
