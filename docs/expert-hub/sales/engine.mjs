// GOVIND AI LABS original synthetic workflow logic. Upstream role definitions are referenced, not executed.
export const roles=[
  {
    "id": "SBD-001",
    "name": "VP Sales",
    "reportsTo": "human-founder",
    "source": null,
    "mission": "Prioritize qualified opportunities and approve internal task handoffs; escalate all external actions."
  },
  {
    "id": "SBD-002",
    "name": "Account Strategist",
    "reportsTo": "SBD-001",
    "source": "sales/sales-account-strategist.md",
    "mission": "Map account needs and stakeholder roles; distinguish evidence from assumptions."
  },
  {
    "id": "SBD-003",
    "name": "Pipeline Analyst",
    "reportsTo": "SBD-001",
    "source": "sales/sales-pipeline-analyst.md",
    "mission": "Calculate probability-weighted pipeline and flag risk."
  },
  {
    "id": "SBD-004",
    "name": "Sales Coach",
    "reportsTo": "SBD-001",
    "source": "sales/sales-coach.md",
    "mission": "Prepare discovery questions and review unsent sales drafts."
  },
  {
    "id": "SBD-005",
    "name": "Sales Engineer",
    "reportsTo": "SBD-001",
    "source": "sales/sales-engineer.md",
    "mission": "Scope technical proof of concept and document limitations."
  }
];
export const pins={
  "agency": "dca2ec4dfad654e7e0b355786aa79566ecdeb7d1",
  "paperclip": "89c6e38ad182962d6deb99f58580b822131316f2",
  "company": "514503bf4f0ca88ebf16d5dc648e085d587f268f"
};
export const fixture=[
  {
    "id": "DEMO-001",
    "account": "Fictional Logistics Co.",
    "need": "Document processing",
    "value": 100000,
    "probability": 30
  },
  {
    "id": "DEMO-002",
    "account": "Fictional Retail Co.",
    "need": "Workflow automation",
    "value": 60000,
    "probability": 20
  },
  {
    "id": "DEMO-003",
    "account": "Fictional Services Co.",
    "need": "Knowledge retrieval",
    "value": 40000,
    "probability": 10
  }
];
export function forecast(items){if(!Array.isArray(items))throw Error("Invalid opportunities");let gross=0,weighted=0;const ids=new Set();for(const x of items){if(!x||typeof x.id!=="string"||!x.id||ids.has(x.id)||!Number.isSafeInteger(x.value)||x.value<0||x.value>100000000||!Number.isInteger(x.probability)||x.probability<0||x.probability>100)throw Error("Invalid opportunity");ids.add(x.id);gross+=x.value;weighted+=x.value*x.probability/100;}if(!Number.isSafeInteger(gross)||!Number.isFinite(weighted))throw Error("Invalid total");return {gross,weighted:Math.round(weighted*100)/100,count:items.length};}
export function gate(action,additionalSpend=0){if(!Number.isFinite(additionalSpend)||additionalSpend!==0)return {allowed:false,reason:"No additional spending authorized"};if(["synthetic-analysis","internal-draft","local-export"].includes(action))return {allowed:true,reason:"Local synthetic work only"};return {allowed:false,reason:"External or unknown action requires separate authorization; this demo cannot execute it"};}
export function buildWorkflow(items){const totals=forecast(items);if(items.some(x=>typeof x.account!=="string"||typeof x.need!=="string"))throw Error("Invalid account description");return {kind:"synthetic-sales-plan",runtime:"none",externalActions:false,totals,tasks:[{owner:"SBD-001",dependsOn:[],deliverable:"Prioritize fictional accounts by weighted opportunity",status:"simulated"},{owner:"SBD-002",dependsOn:["SBD-001"],deliverable:"Document hypothetical account needs and unverified assumptions",status:"simulated"},{owner:"SBD-003",dependsOn:["SBD-002"],deliverable:"Calculate probability-weighted pipeline",status:"simulated"},{owner:"SBD-005",dependsOn:["SBD-002"],deliverable:"Draft technical POC scope; no feasibility claim",status:"simulated"},{owner:"SBD-004",dependsOn:["SBD-003","SBD-005"],deliverable:"Prepare unsent discovery questions",status:"simulated"},{owner:"human-founder",dependsOn:["SBD-004"],deliverable:"Review draft; no outreach or external commitment",status:"approval-required"}]};}
