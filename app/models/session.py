from typing import List, Dict, Any, Optional
from datetime import datetime
from pydantic import BaseModel, Field
from app.models.slots import ConversationSlots

class Session(BaseModel):
    call_id: str
    phone_number: str
    state: str = "GREETING"
    recording_consent: bool = False
    intent: Optional[str] = None
    slots: ConversationSlots = Field(default_factory=ConversationSlots)
    context: List[Dict[str, str]] = Field(default_factory=list, description="Conversation history/messages")
    clarification_count: int = 0
    appointments_created: List[str] = Field(default_factory=list, description="IDs of appointments created in this session")
    timestamp: datetime = Field(default_factory=datetime.now)
    last_activity: datetime = Field(default_factory=datetime.now)

    def update_activity(self):
        self.last_activity = datetime.now()

    def add_message(self, role: str, content: str):
        self.context.append({"role": role, "content": content})
        self.update_activity()
