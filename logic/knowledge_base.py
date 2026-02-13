import json
import os

class KnowledgeBase:
    def __init__(self, file_path="knowledge_base.json"):
        self.file_path = file_path
        self._ensure_file()

    def _ensure_file(self):
        if not os.path.exists(self.file_path):
            with open(self.file_path, 'w') as f:
                json.dump([], f)

    def load_all(self):
        with open(self.file_path, 'r') as f:
            return json.load(f)

    def save_prospect(self, prospect_data):
        data = self.load_all()
        # Check if exists (simple check by name for now, ideal is distinct ID)
        for i, p in enumerate(data):
            if p.get("name") == prospect_data.get("name") and p.get("company") == prospect_data.get("company"):
                data[i] = prospect_data
                break
        else:
            data.append(prospect_data)
            
        with open(self.file_path, 'w') as f:
            json.dump(data, f, indent=2)

    def find_similar(self, company, industry):
        data = self.load_all()
        similar = []
        for p in data:
            # Simple match logic
            if (company and p.get("company", "").lower() == company.lower()) or \
               (industry and p.get("industry", "").lower() == industry.lower()):
                similar.append(p)
        return similar[:3] # Return top 3 matches
