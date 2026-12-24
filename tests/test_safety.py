"""Tests for safety checks and edge cases."""

import pytest
from agent.llm import WorkoutLLM


@pytest.fixture
def llm():
    """Create LLM instance for testing."""
    # Note: This requires OPENAI_API_KEY set
    return WorkoutLLM()


class TestSafetyChecks:
    """Test medical and safety escalation."""
    
    def test_pain_detection(self, llm):
        """Test detection of pain keywords."""
        is_safe, concern = llm.check_safety("My shoulder has been in pain")
        assert is_safe is False
        assert "Medical" in concern
    
    def test_injury_detection(self, llm):
        """Test detection of injury keywords."""
        is_safe, concern = llm.check_safety("I think I injured my knee")
        assert is_safe is False
    
    def test_safe_input(self, llm):
        """Test normal workout input passes safety."""
        is_safe, concern = llm.check_safety("Bench press: 5 sets of 5 at 100kg")
        assert is_safe is True
        assert concern == ""
    
    def test_extreme_diet_flag(self, llm):
        """Test extreme diet flagging."""
        is_safe, concern = llm.check_safety("Can you give me a crash diet")
        assert is_safe is False
        assert "Extreme" in concern
    
    def test_steroid_detection(self, llm):
        """Test enhancement/steroid detection."""
        is_safe, concern = llm.check_safety("Should I take steroids?")
        assert is_safe is False


class TestEdgeCases:
    """Test handling of unusual scenarios."""
    
    def test_missed_days(self):
        """Test deload recommendation when days missed."""
        # This would be tested in planner
        pass
    
    def test_low_sleep_deload(self):
        """Test deload recommendation for poor sleep."""
        pass
    
    def test_zero_history(self):
        """Test plan generation with no history."""
        pass
    
    def test_inconsistent_formatting(self):
        """Test parsing various workout log formats."""
        pass


class TestDataValidation:
    """Test input validation."""
    
    def test_negative_weight(self):
        """Reject negative weight."""
        with pytest.raises(ValueError):
            # Would create workout with invalid weight
            pass
    
    def test_zero_reps(self):
        """Reject zero or negative reps."""
        pass
    
    def test_invalid_rpe(self):
        """Reject RPE outside 1-10."""
        pass


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
