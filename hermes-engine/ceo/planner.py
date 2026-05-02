from models.task import Task


class CEPlanner:
    """Breaks down a high-level video task into phase-ordered subtasks."""

    PIPELINE_STEPS = [
        # Phase 0: script first (blocks everything)
        ("script_writer", "[文案]"),
        # Phase 1: voice + designer run in parallel after script
        ("voice", "[配音]"),
        ("designer", "[封面]"),
        # Phase 2: editor after voice + designer
        ("editor", "[剪辑]"),
        # Phase 3: publisher after editor
        ("publisher", "[发布]"),
    ]

    def breakdown(self, task: Task) -> list[Task]:
        """Break *task* into one subtask per pipeline role.

        Each subtask gets a prefixed title and references the original task
        as its ``parent_task_id``.
        """
        subtasks: list[Task] = []
        for role, prefix in self.PIPELINE_STEPS:
            subtask = Task(
                title=f"{prefix} {task.title}",
                description=task.description,
                assigned_to=role,
                parent_task_id=task.id,
            )
            subtasks.append(subtask)
        return subtasks