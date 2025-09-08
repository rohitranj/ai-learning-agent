"""
AI Service for OpenAI GPT-4o-mini integration.
Handles chat interactions, content analysis, and learning assistance.
"""
from typing import Dict, List, Optional, Any, Tuple
import re
import openai
import structlog
from datetime import datetime

from app.config import settings
from app.models.note import Note
from app.models.user import User

# Initialize logger
logger = structlog.get_logger()

# Initialize OpenAI client
openai.api_key = settings.OPENAI_API_KEY


class AIService:
    """Service for AI-powered learning assistance and content analysis."""
    
    def __init__(self):
        self.client = openai.OpenAI(api_key=settings.OPENAI_API_KEY)
        self.model = settings.OPENAI_MODEL
        self.max_tokens = settings.OPENAI_MAX_TOKENS
        self.temperature = settings.OPENAI_TEMPERATURE
    
    async def chat_with_ai(
        self,
        user_message: str,
        user: User,
        context: Optional[Dict[str, Any]] = None,
        user_notes: Optional[List[Note]] = None
    ) -> Tuple[str, Dict[str, Any]]:
        """
        Generate AI response for user message with context awareness.
        
        Args:
            user_message: User's input message
            user: User making the request
            context: Additional context (note_id, selected_text, etc.)
            user_notes: User's notes for context
            
        Returns:
            Tuple[str, Dict]: AI response and metadata
        """
        try:
            # Build context-aware system prompt
            system_prompt = self._build_system_prompt(user, context, user_notes)
            
            # Prepare messages
            messages = [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_message}
            ]
            
            # Track start time
            start_time = datetime.utcnow()
            
            # Call OpenAI API
            response = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                max_tokens=self.max_tokens,
                temperature=self.temperature
            )
            
            # Calculate processing time
            end_time = datetime.utcnow()
            processing_time = (end_time - start_time).total_seconds() * 1000
            
            # Extract response
            ai_response = response.choices[0].message.content
            
            # Build metadata
            metadata = {
                "model": self.model,
                "prompt_tokens": response.usage.prompt_tokens,
                "completion_tokens": response.usage.completion_tokens,
                "total_tokens": response.usage.total_tokens,
                "temperature": self.temperature,
                "processing_time": processing_time,
                "content_filtered": False,
                "context_notes_count": len(user_notes) if user_notes else 0
            }
            
            logger.info("AI chat response generated",
                       user_id=user.id,
                       tokens_used=metadata["total_tokens"],
                       processing_time=processing_time)
            
            return ai_response, metadata
            
        except Exception as e:
            logger.error("AI chat generation failed", 
                        user_id=user.id, 
                        error=str(e))
            raise Exception(f"AI service error: {str(e)}")
    
    async def summarize_note(
        self,
        note: Note,
        summary_type: str = "brief"
    ) -> Tuple[str, List[str]]:
        """
        Generate AI summary of note content.
        
        Args:
            note: Note to summarize
            summary_type: Type of summary (brief, detailed, key_points)
            
        Returns:
            Tuple[str, List[str]]: Summary text and key concepts
        """
        try:
            prompt = self._build_summary_prompt(note, summary_type)
            
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[{"role": "user", "content": prompt}],
                max_tokens=min(1000, self.max_tokens),
                temperature=0.5  # Lower temperature for summaries
            )
            
            content = response.choices[0].message.content
            
            # Extract summary and key concepts
            summary, key_concepts = self._parse_summary_response(content)
            
            logger.info("Note summary generated",
                       note_id=note.id,
                       summary_type=summary_type,
                       concepts_count=len(key_concepts))
            
            return summary, key_concepts
            
        except Exception as e:
            logger.error("Note summarization failed",
                        note_id=note.id,
                        error=str(e))
            raise Exception(f"Summarization error: {str(e)}")
    
    async def suggest_tags(self, note: Note, max_tags: int = 5) -> List[str]:
        """
        Generate AI-suggested tags for a note.
        
        Args:
            note: Note to analyze
            max_tags: Maximum number of tags to suggest
            
        Returns:
            List[str]: Suggested tags
        """
        try:
            prompt = f"""
            Analyze this note and suggest {max_tags} relevant tags that would help with organization and discovery.
            
            Title: {note.title}
            Category: {note.category or 'None'}
            Content: {note.content[:1000]}...
            
            Return only a comma-separated list of tags, no explanations.
            Tags should be single words or short phrases, lowercase, relevant to the content.
            """
            
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[{"role": "user", "content": prompt}],
                max_tokens=100,
                temperature=0.3
            )
            
            content = response.choices[0].message.content.strip()
            
            # Parse tags
            tags = [tag.strip().lower() for tag in content.split(',') if tag.strip()]
            tags = tags[:max_tags]  # Limit to max_tags
            
            logger.info("Tags suggested for note",
                       note_id=note.id,
                       suggested_tags=tags)
            
            return tags
            
        except Exception as e:
            logger.error("Tag suggestion failed",
                        note_id=note.id,
                        error=str(e))
            return []
    
    async def explain_text(
        self,
        text: str,
        context: Optional[str] = None,
        user: Optional[User] = None
    ) -> str:
        """
        Explain selected text or concept.
        
        Args:
            text: Text to explain
            context: Additional context
            user: User requesting explanation
            
        Returns:
            str: Explanation
        """
        try:
            prompt = f"""
            Explain this text in simple, educational terms suitable for learning:
            
            Text to explain: "{text}"
            {f"Context: {context}" if context else ""}
            
            Provide a clear, concise explanation that helps with understanding and learning.
            """
            
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[{"role": "user", "content": prompt}],
                max_tokens=500,
                temperature=0.6
            )
            
            explanation = response.choices[0].message.content
            
            logger.info("Text explanation generated",
                       text_length=len(text),
                       user_id=user.id if user else None)
            
            return explanation
            
        except Exception as e:
            logger.error("Text explanation failed", error=str(e))
            raise Exception(f"Explanation error: {str(e)}")
    
    async def improve_content(self, content: str, improvement_type: str = "clarity") -> str:
        """
        Suggest improvements for note content.
        
        Args:
            content: Original content
            improvement_type: Type of improvement (clarity, grammar, structure)
            
        Returns:
            str: Improved content suggestions
        """
        try:
            prompts = {
                "clarity": "Improve the clarity and readability of this content while maintaining its meaning:",
                "grammar": "Correct grammar and improve writing quality in this content:",
                "structure": "Improve the structure and organization of this content:"
            }
            
            prompt = f"{prompts.get(improvement_type, prompts['clarity'])}\n\n{content}"
            
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[{"role": "user", "content": prompt}],
                max_tokens=min(len(content.split()) * 2, self.max_tokens),
                temperature=0.5
            )
            
            improved_content = response.choices[0].message.content
            
            logger.info("Content improvement generated",
                       improvement_type=improvement_type,
                       original_length=len(content))
            
            return improved_content
            
        except Exception as e:
            logger.error("Content improvement failed", error=str(e))
            raise Exception(f"Content improvement error: {str(e)}")
    
    def _build_system_prompt(
        self,
        user: User,
        context: Optional[Dict[str, Any]] = None,
        user_notes: Optional[List[Note]] = None
    ) -> str:
        """Build context-aware system prompt for AI chat."""
        
        base_prompt = """You are an AI learning assistant helping users with their studies and note-taking. 
        You provide educational guidance, explanations, and learning support based on the user's context and notes.
        
        Guidelines:
        - Be educational and encouraging
        - Provide clear, structured explanations
        - Suggest learning strategies and next steps
        - Reference the user's notes when relevant
        - Keep responses concise but comprehensive"""
        
        # Add user context
        user_context = f"\nUser: {user.username}"
        if user.learning_preferences:
            prefs = user.learning_preferences
            user_context += f"\nLearning level: {prefs.get('difficulty_level', 'intermediate')}"
            user_context += f"\nDaily goal: {prefs.get('daily_goal_minutes', 30)} minutes"
        
        # Add note context
        notes_context = ""
        if user_notes:
            notes_context = f"\nUser has {len(user_notes)} notes on topics: "
            topics = list(set([note.category for note in user_notes if note.category]))[:5]
            notes_context += ", ".join(topics)
        
        # Add specific context
        specific_context = ""
        if context:
            if context.get("note_id"):
                specific_context += "\nUser is asking about a specific note."
            if context.get("selected_text"):
                specific_context += f"\nUser selected text: '{context['selected_text']}'"
            if context.get("conversation_type"):
                specific_context += f"\nConversation type: {context['conversation_type']}"
        
        return base_prompt + user_context + notes_context + specific_context
    
    def _build_summary_prompt(self, note: Note, summary_type: str) -> str:
        """Build prompt for note summarization."""
        
        prompts = {
            "brief": f"""Provide a brief 2-3 sentence summary of this note:
            
            Title: {note.title}
            Content: {note.content}
            
            Focus on the main points and key takeaways.""",
            
            "detailed": f"""Provide a detailed summary of this note including:
            - Main concepts covered
            - Key points and details
            - Important examples or explanations
            
            Title: {note.title}
            Content: {note.content}""",
            
            "key_points": f"""Extract the key points from this note as a bullet list:
            
            Title: {note.title}
            Content: {note.content}
            
            Format as:
            SUMMARY: [brief overview]
            
            KEY CONCEPTS:
            - [concept 1]
            - [concept 2]
            - [etc.]"""
        }
        
        return prompts.get(summary_type, prompts["brief"])
    
    def _parse_summary_response(self, content: str) -> Tuple[str, List[str]]:
        """Parse AI summary response to extract summary and key concepts."""
        
        # Look for KEY CONCEPTS section
        concepts_match = re.search(r'KEY CONCEPTS?:(.*?)(?:\n\n|\Z)', content, re.DOTALL | re.IGNORECASE)
        
        if concepts_match:
            # Extract summary (everything before KEY CONCEPTS)
            summary_match = re.search(r'SUMMARY:(.*?)(?=KEY CONCEPTS?:)', content, re.DOTALL | re.IGNORECASE)
            summary = summary_match.group(1).strip() if summary_match else content.split('KEY CONCEPTS')[0].strip()
            
            # Extract key concepts
            concepts_text = concepts_match.group(1).strip()
            concepts = []
            for line in concepts_text.split('\n'):
                line = line.strip()
                if line.startswith('-') or line.startswith('•'):
                    concepts.append(line[1:].strip())
                elif line and not line.startswith('SUMMARY'):
                    concepts.append(line)
        else:
            # No structured format, treat entire content as summary
            summary = content
            concepts = []
        
        return summary, concepts


# Global AI service instance
ai_service = AIService()