from models.task import Task


class CEOScheduler:
    PIPELINE_ORDER = [
        "script_writer",       # Phase 0
        "voice", "designer",   # Phase 1 (parallel)
        "editor",              # Phase 2
        "publisher",           # Phase 3
    ]

    def determine_order(self, subtasks: list[Task]) -> list[Task]:
        def order_key(t: Task) -> int:
            try:
                return self.PIPELINE_ORDER.index(t.assigned_to)
            except ValueError:
                return 99
        return sorted(subtasks, key=order_key)

    def group_parallel(self, subtasks: list[Task]) -> list[list[Task]]:
        ordered = self.determine_order(subtasks)
        groups = []
        current_group = []
        current_order = -1

        for t in ordered:
            try:
                o = self.PIPELINE_ORDER.index(t.assigned_to)
            except ValueError:
                o = 99
            if current_order < 0 or o == current_order:
                current_group.append(t)
            else:
                if current_group:
                    groups.append(current_group)
                current_group = [t]
            current_order = o
        if current_group:
            groups.append(current_group)
        return groups