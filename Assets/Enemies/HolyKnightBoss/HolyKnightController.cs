using Alpha.Combat;
public class HolyKnightController : EnemyController
{
    public override void HandleCutDistanceToPlayer()
    {
        enemyCombatState.TryStart(EnemyActions.Special);
    }

    public override void HandleTargetInLateralAttack()
    {
        enemyCombatState.TryStart(EnemyActions.Spin);
    }
}
