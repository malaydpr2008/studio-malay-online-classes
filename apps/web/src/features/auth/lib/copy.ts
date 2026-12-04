// Fixed copy of the sign-in screens (contracts/ui.md §1–§3). Fixed so nothing about accounts leaks.
export const COPY = {
  sessionEnded: "Your session ended. Sign in to continue.",
  passwordChanged: "Password changed. Sign in with your new password.",
  badCredentials: "Email or password is wrong.",
  tooMany: "Too many attempts. Try again later.",
  socialNotLinked:
    "No Story Studio account is linked to this Google address. Sign in with your password, then link Google on your profile.",
  network: "Could not reach the server. Check your connection and try again.",
  wrongCode: "That code didn't work. Check your app and try again.",
  wrongPassword: "That password didn't work.",
  confirmAgain: "Please confirm your password again.",
  tickBox: "Tick the box to confirm you saved the codes.",
  resetSent: "If an account uses this email, a reset link is on its way. Check your inbox.",
  resetInvalid: "This reset link is invalid or has expired.",
  passwordsDiffer: "The passwords don't match.",
  somethingWrong: "Something went wrong. Try again.",
} as const;
