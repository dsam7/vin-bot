from typing import Any, Dict, Optional


class HeadToHeadHelper:
    """Compares two players over the saved sessions they both played."""

    def compare(self, first: Dict[str, Any], second: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """
        Build a head-to-head comparison from two player profit histories.

        Args:
            first: Result of PokerStatsDB.get_player_profit_history
            second: Result of PokerStatsDB.get_player_profit_history

        Returns:
            Comparison dictionary, or None if the players share no sessions
        """
        first_sessions = self._totals_by_session(first)
        second_sessions = self._totals_by_session(second)

        # Histories are already chronological, so keep the first player's order
        shared_ids = [session_id for session_id in first_sessions if session_id in second_sessions]
        if not shared_ids:
            return None

        sessions = [
            {
                'session_id': session_id,
                'session_date': first_sessions[session_id]['session_date'],
                'profits': [
                    first_sessions[session_id]['profit'],
                    second_sessions[session_id]['profit'],
                ],
            }
            for session_id in shared_ids
        ]

        players = []
        for index, (history, by_session) in enumerate(
            ((first, first_sessions), (second, second_sessions))
        ):
            profit = round(sum(by_session[session_id]['profit'] for session_id in shared_ids), 2)
            hands = sum(by_session[session_id]['hands_played'] for session_id in shared_ids)
            players.append({
                'name': history['canonical_name'],
                'finished_ahead': sum(1 for s in sessions if self._leader(s) == index),
                'profit': profit,
                'hands': hands,
                'profit_per_100': (profit / hands * 100) if hands else 0.0,
            })

        # Consecutive most recent sessions with the same leader; a tie ends it
        streak_leader = self._leader(sessions[-1])
        streak = 0
        if streak_leader is not None:
            for session in reversed(sessions):
                if self._leader(session) != streak_leader:
                    break
                streak += 1

        # On equal gaps, report the most recent one
        biggest = max(reversed(sessions), key=self._gap)

        return {
            'players': players,
            'sessions': sessions,
            'ties': sum(1 for s in sessions if self._leader(s) is None),
            'streak': {'leader': streak_leader, 'length': streak},
            'biggest_gap': {
                'leader': self._leader(biggest),
                'amount': self._gap(biggest),
                'session_date': biggest['session_date'],
            },
        }

    def _totals_by_session(self, history: Dict[str, Any]) -> Dict[int, Dict[str, Any]]:
        """Sum rows per session, since aliases can give a player several."""
        totals = {}
        for row in history.get('sessions', []):
            total = totals.setdefault(row['session_id'], {
                'session_date': row.get('session_date') or '',
                'profit': 0.0,
                'hands_played': 0,
            })
            total['profit'] = round(total['profit'] + (row.get('profit') or 0.0), 2)
            total['hands_played'] += row.get('hands_played') or 0
        return totals

    def _leader(self, session: Dict[str, Any]) -> Optional[int]:
        first, second = session['profits']
        if first == second:
            return None
        return 0 if first > second else 1

    def _gap(self, session: Dict[str, Any]) -> float:
        first, second = session['profits']
        return round(abs(first - second), 2)
