"""
User authentication and account service.
"""
from uuid import UUID
from sqlalchemy.orm import Session

from app.db.models import User, Account, UserRole, AccountStatus
from app.core.security import hash_password, create_access_token


class UserNotFoundError(Exception):
    """User not found exception."""

    pass


class InvalidCredentialsError(Exception):
    """Invalid credentials exception."""

    pass


class UserAlreadyExistsError(Exception):
    """User already exists exception."""

    pass


class AuthService:
    """
    Service for user authentication and account management.
    """

    @staticmethod
    def register_user(
        db: Session,
        email: str,
        password: str,
        account_name: str,
    ) -> tuple[User, Account]:
        """
        Register a new user and create associated account.

        Args:
            db: Database session
            email: User email
            password: Plain text password
            account_name: Account organization name

        Returns:
            Tuple of (created User, created Account)

        Raises:
            UserAlreadyExistsError: If email already registered
        """
        # Check if user already exists
        existing_user = db.query(User).filter(User.email == email).first()
        if existing_user:
            raise UserAlreadyExistsError(f"User with email {email} already exists")

        # Create account
        account = Account(
            name=account_name,
            status=AccountStatus.ACTIVE,
        )
        db.add(account)
        db.flush()  # Get account.id

        # Create user
        user = User(
            account_id=account.id,
            email=email,
            password_hash=hash_password(password),
            role=UserRole.CUSTOMER,
            is_active=True,
        )
        db.add(user)
        db.commit()

        return user, account

    @staticmethod
    def login_user(
        db: Session,
        email: str,
        password: str,
    ) -> tuple[User, str]:
        """
        Authenticate user and return access token.

        Args:
            db: Database session
            email: User email
            password: Plain text password

        Returns:
            Tuple of (User, access_token)

        Raises:
            UserNotFoundError: If user not found
            InvalidCredentialsError: If password is incorrect
        """
        from app.core.security import verify_password

        user = db.query(User).filter(User.email == email).first()
        if not user:
            raise UserNotFoundError(f"User {email} not found")

        if not user.is_active:
            raise InvalidCredentialsError("User account is inactive")

        if not verify_password(password, user.password_hash):
            raise InvalidCredentialsError("Invalid password")

        token = create_access_token(str(user.id))
        return user, token

    @staticmethod
    def get_user_by_id(db: Session, user_id: UUID) -> User:
        """
        Get user by ID.

        Args:
            db: Database session
            user_id: User ID

        Returns:
            User object

        Raises:
            UserNotFoundError: If user not found
        """
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            raise UserNotFoundError(f"User {user_id} not found")
        return user

    @staticmethod
    def get_account_by_id(db: Session, account_id: UUID) -> Account:
        """
        Get account by ID.

        Args:
            db: Database session
            account_id: Account ID

        Returns:
            Account object
        """
        account = db.query(Account).filter(Account.id == account_id).first()
        return account


auth_service = AuthService()
