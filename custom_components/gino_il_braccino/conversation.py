"""Gino come agente di conversazione, da scegliere negli assistenti vocali."""

from typing import Literal

from homeassistant.components import conversation
from homeassistant.const import MATCH_ALL

from .entity import GinoEntity
from .voce import a_voce


async def async_setup_entry(hass, entry, async_add_entities) -> None:
    """Crea l'agente."""
    async_add_entities([Conversazione(entry.runtime_data, "conversazione")])


class Conversazione(GinoEntity, conversation.ConversationEntity):
    """Risponde alle domande. Non comanda nulla."""

    @property
    def supported_languages(self) -> list[str] | Literal["*"]:
        """Capisce quello che capisce l'AI scelta."""
        return MATCH_ALL

    async def _async_handle_message(self, user_input, chat_log) -> conversation.ConversationResult:
        """Una domanda, una risposta."""
        testo = a_voce(await self.coordinator.async_rispondi(user_input.text))
        chat_log.async_add_assistant_content_without_tools(
            conversation.AssistantContent(agent_id=user_input.agent_id, content=testo)
        )
        return conversation.async_get_result_from_chat_log(user_input, chat_log)
