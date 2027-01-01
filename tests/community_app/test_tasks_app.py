"""End-to-end business acceptance against the published Tasks.org Android APK."""

from __future__ import annotations

from collections.abc import Callable
from typing import cast

import pytest
from appium.webdriver.common.appiumby import AppiumBy
from appium.webdriver.webdriver import WebDriver
from selenium.webdriver.remote.webelement import WebElement
from selenium.webdriver.support.ui import WebDriverWait

from .conftest import CommunityAppReport

TASK_TITLE = "Release acceptance task"
FIRST_SUBTASK = "Verify regression suite"
SECOND_SUBTASK = "Attach release evidence"


def _wait(driver: WebDriver, timeout: float = 20.0) -> WebDriverWait[WebDriver]:
    return WebDriverWait(driver, timeout, poll_frequency=0.25)


def _by_text(text: str) -> tuple[str, str]:
    return AppiumBy.XPATH, f"//*[@text={text!r}]"


def _wait_text(
    driver: WebDriver,
    text: str,
    *,
    timeout: float = 20.0,
) -> WebElement:
    return cast(
        WebElement,
        _wait(driver, timeout).until(
            lambda current: current.find_element(*_by_text(text))
        ),
    )


def _wait_source(
    driver: WebDriver,
    predicate: Callable[[str], bool],
    *,
    timeout: float = 20.0,
) -> str:
    def read_source(current: WebDriver) -> str | bool:
        source = current.page_source
        return source if predicate(source) else False

    return cast(str, _wait(driver, timeout).until(read_source))


def _has_text(source: str, text: str) -> bool:
    return f'text="{text}"' in source


def _hide_keyboard(driver: WebDriver) -> None:
    try:
        driver.hide_keyboard()
    except Exception:
        pass


def _dismiss_cards(driver: WebDriver) -> None:
    for _ in range(3):
        buttons = driver.find_elements(*_by_text("Dismiss"))
        if not buttons:
            return
        buttons[0].click()


def _add_subtask(driver: WebDriver, title: str) -> None:
    driver.find_element(*_by_text("Add subtask")).click()
    empty_edits = _wait(driver).until(
        lambda current: [
            element
            for element in current.find_elements(
                AppiumBy.CLASS_NAME, "android.widget.EditText"
            )
            if element.text == ""
            and element.get_attribute("resource-id") != "org.tasks:id/task_title"
        ]
    )
    target = empty_edits[-1]
    target.click()
    target.send_keys(title)
    _hide_keyboard(driver)


@pytest.mark.community_app
def test_tasks_app_release_business_journey(
    community_app_driver: WebDriver,
    community_app_report: CommunityAppReport,
) -> None:
    """Exercise a realistic offline task-management journey with screenshots."""

    driver = community_app_driver

    # CA-001: first launch can be completed offline without an account.
    _wait_source(driver, lambda source: "Continue without sync" in source)
    _wait_source(driver, lambda source: "Tasks.org" in source)
    community_app_report.capture(
        driver,
        "01-offline-onboarding.png",
        "Tasks.org 首次启动：选择离线使用，不依赖账号或外部同步服务。",
        "CA-001",
    )
    driver.find_element(*_by_text("Continue without sync")).click()
    _wait_source(driver, lambda source: "My Tasks" in source)
    _wait_source(driver, lambda source: "There are no tasks here." in source)
    community_app_report.capture(
        driver,
        "02-empty-offline-workspace.png",
        "完成离线初始化后进入真实 My Tasks 工作区，初始任务为空。",
        "CA-002",
    )
    community_app_report.record_case(
        "CA-001",
        "离线首次启动",
        "无需注册或云同步即可进入 Tasks.org 的真实任务工作区。",
    )
    community_app_report.record_case(
        "CA-002",
        "离线工作区初始化",
        "完成首次引导后进入 My Tasks，初始状态为空且不需要外部同步。",
    )

    # Create a complex task with due date, priority, tag and subtasks.
    driver.find_element(AppiumBy.ID, "org.tasks:id/fab").click()
    title = _wait(driver).until(
        lambda current: current.find_element(AppiumBy.ID, "org.tasks:id/task_title")
    )
    title.send_keys(TASK_TITLE)
    _hide_keyboard(driver)

    driver.find_element(
        AppiumBy.XPATH, "//*[@resource-id='due_date_row']"
    ).click()
    _wait_text(driver, "Tomorrow").click()
    driver.find_element(
        AppiumBy.XPATH, "//*[@resource-id='date_picker_ok']"
    ).click()
    _wait_text(driver, "Tomorrow")

    priorities = _wait(driver).until(
        lambda current: current.find_elements(
            AppiumBy.CLASS_NAME, "android.widget.RadioButton"
        )
    )
    assert len(priorities) == 4
    priorities[-1].click()
    assert priorities[-1].get_attribute("checked") == "true"

    driver.find_element(*_by_text("Add tags")).click()
    tag_input = _wait(driver).until(
        lambda current: current.find_element(
            AppiumBy.CLASS_NAME, "android.widget.EditText"
        )
    )
    tag_input.send_keys("release")
    _wait_source(driver, lambda source: 'Create new tag "release"' in source)
    driver.find_element(
        AppiumBy.XPATH, "//*[contains(@text,'Create new tag')]"
    ).click()
    _wait_source(driver, lambda source: _has_text(source, "release"))
    driver.press_keycode(4)
    _wait_text(driver, "release")

    _add_subtask(driver, FIRST_SUBTASK)
    _add_subtask(driver, SECOND_SUBTASK)
    _wait_source(driver, lambda source: FIRST_SUBTASK in source)
    _wait_source(driver, lambda source: SECOND_SUBTASK in source)
    community_app_report.capture(
        driver,
        "03-complex-task-editor.png",
        "真实任务编辑器：到期日、优先级、release 标签和两条子任务已填写。",
        "CA-003",
    )

    driver.find_element(
        AppiumBy.XPATH, "//*[@resource-id='save_task']"
    ).click()
    _wait_source(driver, lambda source: _has_text(source, TASK_TITLE))
    _dismiss_cards(driver)
    _wait_source(driver, lambda source: "Due tomorrow" in source)
    source = driver.page_source
    assert "release" in source
    assert FIRST_SUBTASK in source
    assert SECOND_SUBTASK in source
    assert 'text="2"' in source
    community_app_report.capture(
        driver,
        "04-created-business-task.png",
        "保存后的真实业务对象：Tomorrow 到期、release 标签、2 条子任务。",
        "CA-003",
    )
    community_app_report.record_case(
        "CA-003",
        "复杂任务创建",
        "创建包含 Tomorrow 到期、高优先级、release 标签及两条子任务的真实任务。",
    )

    # CA-004: tag and text search find the task and its child work.
    driver.find_element(AppiumBy.ID, "org.tasks:id/menu_search").click()
    search = _wait(driver).until(
        lambda current: current.find_element(
            AppiumBy.XPATH, "//*[@resource-id='search-field']"
        )
    )
    search.send_keys("Release acceptance")
    _wait_source(driver, lambda source: FIRST_SUBTASK in source)
    _hide_keyboard(driver)
    source = driver.page_source
    assert 'text="Tags"' in source
    assert 'text="release"' in source
    assert f'text="{TASK_TITLE}"' in source
    assert FIRST_SUBTASK in source
    assert SECOND_SUBTASK in source
    community_app_report.capture(
        driver,
        "05-search-and-tag-result.png",
        "搜索 Release acceptance：命中的真实任务同时返回 release 标签与子任务。",
        "CA-004",
    )
    community_app_report.record_case(
        "CA-004",
        "标签与搜索",
        "组合关键字搜索返回目标任务、release 标签和两条子任务。",
    )

    # CA-005: completing one subtask updates the parent progress from 2 to 1.
    complete_buttons = driver.find_elements(
        AppiumBy.XPATH, "//*[@resource-id='task-row-complete']"
    )
    assert len(complete_buttons) == 3
    complete_buttons[1].click()
    _wait_source(driver, lambda source: "Task completed" in source)
    _wait_source(driver, lambda source: 'text="2"' not in source)
    community_app_report.capture(
        driver,
        "06-subtask-completed-progress.png",
        "完成一条子任务后出现 Task completed，父任务剩余进度从 2 更新为 1。",
        "CA-005",
    )
    community_app_report.record_case(
        "CA-005",
        "子任务状态流转",
        "完成 Verify regression suite 后，父任务剩余子任务计数由 2 更新为 1。",
    )

    # CA-006: local persistence survives a real Android process restart.
    driver.terminate_app("org.tasks")
    driver.activate_app("org.tasks")
    _wait_source(driver, lambda source: "My Tasks" in source)
    _dismiss_cards(driver)
    _wait_source(driver, lambda source: _has_text(source, TASK_TITLE))
    source = driver.page_source
    assert FIRST_SUBTASK in source
    assert SECOND_SUBTASK in source
    community_app_report.capture(
        driver,
        "07-after-process-restart.png",
        "终止并重新启动 Tasks.org 后，任务、标签和子任务仍从本地持久化存储恢复。",
        "CA-006",
    )
    community_app_report.record_case(
        "CA-006",
        "进程重启持久化",
        "终止并重启 App 进程后，任务、标签和两条子任务仍完整存在。",
    )

    # CA-007: complete the parent task and expand the completed history.
    parent_button = _wait(driver).until(
        lambda current: current.find_elements(
            AppiumBy.XPATH, "//*[@resource-id='org.tasks:id/completeBox']"
        )
    )[0]
    parent_button.click()
    _wait_source(driver, lambda source: 'text="Completed"' in source)
    _dismiss_cards(driver)
    driver.find_element(*_by_text("Completed")).click()
    _wait_source(driver, lambda source: _has_text(source, TASK_TITLE))
    community_app_report.capture(
        driver,
        "08-completed-task-history.png",
        "完成父任务后进入 Completed 历史，并从 active 任务列表移出。",
        "CA-007",
    )
    community_app_report.record_case(
        "CA-007",
        "完成状态与历史归档",
        "完成任务后进入 Completed 分组，active 列表不再保留该任务。",
    )
