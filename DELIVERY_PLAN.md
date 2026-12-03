# Lovender Kweyu — CV and data science portfolio

## Steps
- [x] Build three independently reproducible analysis projects using real public datasets.
- [x] Integrate an accessible React portfolio and evidence-backed dashboards.
- [x] Produce polished PDF, editable Word and ATS CV materials.
- [x] Test analytics, dashboard interactions, responsiveness and document output.
- [ ] Publish source and temporary website where authenticated access permits.

Temporary website is live through a Cloudflare Quick Tunnel and verified externally. Source publication to `lovendeer` remains blocked: the only stored GitHub account is `DavidMuthama`. Public-safe source, account-guarded publication script and GitHub Pages workflow are ready; no publication to the wrong account was attempted.

## Contract
Project directories: projects/retail, projects/mobility, projects/churn. Each owns its Python pipeline, README, requirements, tests, notebook and output artifacts. Dashboard JSON is written to public/data/{slug}.json. Do not commit raw datasets, customer-level records, secrets or model binaries. Preserve reproducible download URLs, license attribution, hashes and cleaning counts. No fabricated metrics. Portfolio projects are educational demonstrations, not client deployments. Freelance work is user-confirmed but dates, clients and outcomes are unspecified.

Frontend lives in src/ and is a Vite React static build. Editorial visual direction: ink/ivory/teal with distinct amber/blue chart accents. Dashboard files should load by relative Vite BASE_URL and support GitHub Pages subpaths. Public CV downloads must not expose phone/referee contacts.

## Dashboard JSON schema
All three pipelines produce the following common keys; extra domain keys allowed:
`{slug,title,subtitle,source:{name,url,license,note},generatedAt,overview:{rows,cleanRows,features,period},kpis:[{label,value,unit?,detail?}],quality:[{label,value,detail?}],insights:[{title,body}],charts:[{id,title,type:"bar"|"line"|"scatter",xKey,yKey,series?:string[],data:[object],note?}],models:[{name,metrics:{metricName:number},note?}],methodology:[string],limitations:[string]}`.
Numbers must be finite; JSON cannot contain NaN. All dashboard chart data must derive from real pipeline output. Small aggregate chart data only, not raw PII. User can download findings JSON. UI must explain filters change EDA views, not held-out model scores.
