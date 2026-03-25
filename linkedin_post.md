I built two analytics tools under Axon Metrics — and I'm making them available.

Working as a data scientist, I've been fortunate to be in an environment that gave me real freedom to learn, experiment, and design internal products end to end. That hands-on experience — building tools that people actually use day to day — is what motivated me to generalize what I learned into standalone products that any team can benefit from.

After months of working with real platform data, I noticed the same two problems kept coming up: teams don't know their platform is unhealthy until users complain, and marketing teams segment audiences manually in spreadsheets.

So I built the tools I wished existed.

𝗣𝗹𝗮𝘁𝗳𝗼𝗿𝗺𝗪𝗮𝘁𝗰𝗵 — Platform Health & User Journey Monitoring
→ 16 KPIs tracked with statistical anomaly detection (z-score + seasonal adjustment — not just thresholds)
→ Automated root cause investigation when something goes wrong
→ User journey trees and funnel analysis to see how people actually move through your product
→ The system flags issues before your users do

Technical documentation: https://github.com/Parsa-Hajian/AxonMetrics/blob/main/docs/platformwatch_documentation.html

𝗣𝗲𝗿𝘀𝗼𝗻𝗮𝟯𝟲𝟬 — User Segmentation & Ad-to-Segment Matching
→ 10 segmentation dimensions (geographic, demographic, engagement, RFM, lifecycle, interest, and more)
→ Progressive filtering — stack segments to narrow your audience step by step
→ Predictive models: churn probability, lifetime value, interest affinity
→ Describe your ad, get the best-fit audience segments with scored recommendations

Technical documentation: https://github.com/Parsa-Hajian/AxonMetrics/blob/main/docs/persona360_documentation.html

Both are self-hosted, Docker-ready, and built with Flask + SQLite (extensible to PostgreSQL). Your data stays on your infrastructure.

The full source, documentation, and a product catalogue are on GitHub:
https://github.com/Parsa-Hajian/AxonMetrics

If you're a product team that needs better health monitoring, or a marketing team tired of manual segmentation — I'd like to hear from you.

#Analytics #DataEngineering #ProductAnalytics #MarketingTech #Segmentation #Python #OpenSource
