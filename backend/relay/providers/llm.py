"""Language-model provider interface. Keyless implementation; Claude arrives in AI mode."""
from ..engines import teacher_log


def parse_log(cur, transcript, subject, section, teacher):
    return teacher_log.parse(cur, transcript, subject, section)


def ai_mode() -> bool:
    return False


def call_judge(cur):
    return None


def judge_homework(cur, item, said):
    return None


def story(cur, item, story, said):
    return story


def judge_run(item, said):
    return None
