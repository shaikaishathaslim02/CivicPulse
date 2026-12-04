const translations = {
  en: {
    Overview: "Overview", Reports: "Reports", "Issue map": "Issue map", Prevention: "Prevention",
    WORKSPACE: "WORKSPACE", "New report": "New report", "Interactive demo data": "Interactive demo data",
    "Sign in": "Sign in", "A clearer view of your city.": "A clearer view of your city.",
    "Reports from your community": "Reports from your community", "What needs attention?": "What needs attention?",
    "Short title": "Short title", "Issue type": "Issue type", "What happened?": "What happened?",
    "Nearby address": "Nearby address", "Photo evidence": "Photo evidence", Latitude: "Latitude",
    Longitude: "Longitude", "Use my location": "Use my location", Cancel: "Cancel", "Submit report": "Submit report",
  },
  hi: {
    Overview: "अवलोकन", Reports: "रिपोर्ट", "Issue map": "समस्या मानचित्र", Prevention: "रोकथाम",
    WORKSPACE: "कार्यस्थल", "New report": "नई रिपोर्ट", "Interactive demo data": "इंटरैक्टिव डेमो डेटा",
    "Sign in": "साइन इन", "A clearer view of your city.": "अपने शहर की बेहतर तस्वीर।",
    "Reports from your community": "आपके समुदाय की रिपोर्ट", "What needs attention?": "किस समस्या पर ध्यान दें?",
    "Short title": "संक्षिप्त शीर्षक", "Issue type": "समस्या का प्रकार", "What happened?": "क्या हुआ?",
    "Nearby address": "पास का पता", "Photo evidence": "फोटो प्रमाण", Latitude: "अक्षांश",
    Longitude: "देशांतर", "Use my location": "मेरी लोकेशन लें", Cancel: "रद्द करें", "Submit report": "रिपोर्ट भेजें",
  },
};

export function translate(language, text) {
  return translations[language]?.[text] || translations.en[text] || text;
}