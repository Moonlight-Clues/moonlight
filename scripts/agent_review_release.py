"""Tickets D12 and AG5H-r. The release run of the agent review.

One command, rerun at each release: the saved prompts go to two assistants (Claude and Gemini), each calling
Moonlight's private MCP service over HTTP. Everything else (the tools and their real arguments, the identity
token, the team header x-moonlight-team: 1 on every MCP request, the saved calls and answers, the automatic
checks, the spend cap) is scripts/agent_review.py's; read its docstring first.

    python3 scripts/agent_review_release.py --out DIR

That is a DRY RUN: stub assistants, stub server, no network, no spend. A real run needs --real AND
--shreshth-go (only after Shreshth's go), plus the Gemini model and its prices:

    python3 scripts/agent_review_release.py --out DIR --real --shreshth-go \
        --gemini-model NAME --gemini-usd-per-mtok-in X --gemini-usd-per-mtok-out Y

with MOONLIGHT_MCP_URL, MOONLIGHT_MCP_ID_TOKEN, ANTHROPIC_API_KEY and GEMINI_API_KEY in the environment.

Prompts: scripts/agent_review_release_prompts.txt, six PLACEHOLDERS until MAIN writes the real 30
(EXPECTED_PROMPTS). Any file shape agent_review.py reads works.
"""

import pathlib
import sys
from typing import Optional, Sequence

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import agent_review  # noqa: E402  (tickets AG5H, AG5H-r)

ROOT = agent_review.ROOT
DEFAULT_PROMPTS = ROOT / "scripts" / "agent_review_release_prompts.txt"
EXPECTED_PROMPTS = 30
TWO = "The release run asks both assistants (claude,gemini). Nothing was sent."


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = agent_review.build_parser(
        "Release run of the agent review (ticket D12). A dry run unless --real --shreshth-go.",
        questions_default=DEFAULT_PROMPTS, assistants_default=",".join(agent_review.ASSISTANTS))
    args = parser.parse_args(argv)
    try:
        assistants = agent_review.assistants_of(args)
        if sorted(assistants) != sorted(agent_review.ASSISTANTS):
            raise agent_review.AgentReviewError(TWO)
        count = len(agent_review.read_questions(args.questions))
        note = "PLACEHOLDER prompts: %d of %d. " % (count, EXPECTED_PROMPTS) if count != EXPECTED_PROMPTS else ""
        _, message = agent_review.run(args, assistants, title="Agent review (release run)", note=note,
                                      extra={"prompts_expected": EXPECTED_PROMPTS})
    except agent_review.AgentReviewError as error:
        print(agent_review.scrub(str(error)), file=sys.stderr)
        return 1
    print(agent_review.scrub(message))
    return 0


if __name__ == "__main__":
    sys.exit(main())
