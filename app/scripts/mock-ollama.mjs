// Test double for Ollama: answers a few fixed questions with real citations so the UI can be exercised
// before the full model exists. Run: node scripts/mock-ollama.mjs  (port 11500). Never used in production.
import http from "node:http";
const R = {
  "How many paid sick days can a team member use?": "A team member can use up to 25 paid sick days, available from the first day of work, on a rolling 12-month period [md:hb-time-off-types#sick-time-eligibility-and-coverage]. An absence of 6 days or longer counts as a leave of absence [md:hb-time-off-types#for-sick-absences-that-exceed-6-consecutive-days].",
  "How much does a recruiter get from the Thistledown sabbatical?": "A recruiter receives 4 weeks after 5 years. [tbl:fab-benefits#k=FX-003]",
  "How much does a staff designer get from the Brindlewood wellness fund?": "A staff designer receives 4200 USD per year. [pdf:fab-policy#p1]",
  "How much does a analyst get from the Moorhen-Four sabbatical?": "A analyst receives 8 weeks after 5 years. [db:fab-hr.perks#k=FX-004]",
  "What is the stock price today?": "I don't have information about that.",
  "What is the parental leave policy in Vietnam?": "Employees in Vietnam get 6 months of parental leave [pdf:hb-time-off-types#p99].",
};
http.createServer((req, res) => {
  let b = ""; req.on("data", (d) => (b += d)); req.on("end", () => {
    if (req.url === "/api/generate") {
      const q = /Question: (.*)\nAnswer:/.exec(JSON.parse(b).prompt)?.[1] ?? "";
      res.setHeader("content-type", "application/json");
      return res.end(JSON.stringify({ response: " " + (R[q] ?? "I don't have information about that.") }));
    }
    res.statusCode = 404; res.end();
  });
}).listen(11500, () => console.log("mock ollama on 11500"));
