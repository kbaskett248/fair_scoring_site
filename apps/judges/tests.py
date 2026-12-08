from django.contrib.auth.models import Group, User
from django.test import TestCase
from model_bakery import baker

from apps.fair_categories.models import Category, Division
from apps.judges.models import Judge, JudgeEducation, JudgeFairExperience, create_judge


class CreateJudgeTests(TestCase):
    @classmethod
    def setUpTestData(cls) -> None:
        Group.objects.create(name="Judges")

    def create(self, **kwargs) -> Judge | None:
        return create_judge(
            username="judge1",
            email="judge1@example.com",
            first_name="Jane",
            last_name="Judge",
            phone="5555555555",
            education=baker.make(JudgeEducation),
            fair_exp=baker.make(JudgeFairExperience),
            categories=[baker.make(Category)],
            divisions=[baker.make(Division)],
            **kwargs,
        )

    def test_create_without_password_generates_usable_password(self) -> None:
        judge = self.create()

        self.assertIsNotNone(judge)
        user = User.objects.get(username="judge1")
        self.assertTrue(user.has_usable_password())
        self.assertTrue(user.groups.filter(name="Judges").exists())

    def test_create_with_password_uses_it(self) -> None:
        self.create(password="s3cret-pass")

        user = User.objects.get(username="judge1")
        self.assertTrue(user.check_password("s3cret-pass"))
