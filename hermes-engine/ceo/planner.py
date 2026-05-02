from models.task import Task


class CEPlanner:
    """Breaks down a high-level video task into specialised subtasks."""

    PIPELINE_STEPS = [
        ("script_writer", "[文案]"),
        ("creative", "[创意]"),
        ("designer", "[素材]"),
        ("voice", "[配音]"),
        ("editor", "[剪辑]"),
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