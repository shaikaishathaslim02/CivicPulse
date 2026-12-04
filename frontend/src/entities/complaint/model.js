const minutesAgo = (minutes) => new Date(Date.now() - minutes * 60_000).toISOString();

export const demoComplaints = [
  { id: 1048, title: "Deep pothole near the school crossing", description: "A deep pothole has formed across the eastbound lane, forcing cyclists into traffic. It is especially difficult to see after rain.", category: "pothole", status: "in_progress", address: "12th Ave & Pine Street", latitude: 37.7768, longitude: -122.4162, priority_score: 91, department: "Roads & transport", created_at: minutesAgo(95), due_at: minutesAgo(-210), reporter: { first_name: "Aisha", last_name: "T." } },
  { id: 1047, title: "Overflowing bins at Market Square", description: "Public bins have been overflowing since yesterday evening. Litter is spreading along the south entrance.", category: "garbage", status: "assigned", address: "Market Square, south entrance", latitude: 37.7794, longitude: -122.4131, priority_score: 78, department: "Sanitation", created_at: minutesAgo(260), due_at: minutesAgo(-420), reporter: { first_name: "Marco", last_name: "L." } },
  { id: 1046, title: "Streetlight out on Cedar Lane", description: "Three lights along the walking path are not working, leaving the block dark at night.", category: "streetlight", status: "submitted", address: "Cedar Lane near 8th", latitude: 37.7732, longitude: -122.4218, priority_score: 62, department: "Public works", created_at: minutesAgo(480), due_at: minutesAgo(-720), reporter: { first_name: "Nina", last_name: "R." } },
  { id: 1045, title: "Water pooling beside the library", description: "A steady leak is pooling on the pavement beside the library entrance.", category: "water_leakage", status: "repair_submitted", address: "Civic Library, west entrance", latitude: 37.7818, longitude: -122.4089, priority_score: 73, department: "Water services", created_at: minutesAgo(820), due_at: minutesAgo(-90), reporter: { first_name: "Aisha", last_name: "T." } },
  { id: 1044, title: "Blocked drain after heavy rain", description: "The storm drain is packed with leaves and water is covering the curb ramp.", category: "drainage", status: "triaged", address: "Oak Street & 10th Ave", latitude: 37.7745, longitude: -122.4125, priority_score: 84, department: "Water services", created_at: minutesAgo(1120), due_at: minutesAgo(-500), reporter: { first_name: "Dev", last_name: "S." } },
  { id: 1043, title: "Cracked sidewalk by the bus stop", description: "Raised concrete has created a trip hazard in the main path to the bus stop.", category: "infrastructure", status: "resolved", address: "Pine Street bus stop 14", latitude: 37.7782, longitude: -122.4193, priority_score: 48, department: "Roads & transport", created_at: minutesAgo(1800), due_at: minutesAgo(120), reporter: { first_name: "Maya", last_name: "C." } },
  { id: 1042, title: "Pothole widening on Willow Road", description: "A second pothole is forming next to the repaired patch and is growing quickly.", category: "pothole", status: "submitted", address: "Willow Road at 6th", latitude: 37.7718, longitude: -122.4171, priority_score: 69, department: "Roads & transport", created_at: minutesAgo(2580), due_at: minutesAgo(-950), reporter: { first_name: "Sam", last_name: "P." } },
];

export const categoryLabels = {
  pothole: "Pothole", garbage: "Waste & litter", drainage: "Drainage",
  water_leakage: "Water leak", streetlight: "Streetlight", infrastructure: "Infrastructure",
};

export const statusLabels = {
  submitted: "Submitted", triaged: "Triaged", assigned: "Assigned", in_progress: "In progress",
  repair_submitted: "Verify repair", resolved: "Resolved", disputed: "Disputed",
  reopened: "Reopened", rejected: "Rejected",
};

export const demoRecommendations = [
  { category: "pothole", report_count: 18, priority_score: 91, action: "Inspect the 12th Ave and Willow Road corridor before the next rainfall." },
  { category: "drainage", report_count: 12, priority_score: 84, action: "Clear storm drains around Oak Street and the lower market blocks." },
  { category: "streetlight", report_count: 9, priority_score: 76, action: "Schedule a night audit along Cedar Lane's pedestrian route." },
];