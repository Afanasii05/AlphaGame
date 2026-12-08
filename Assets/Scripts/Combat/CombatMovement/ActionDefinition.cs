
using System;
using System.Collections.Generic;
using UnityEngine;
namespace Alpha.Combat
{
    public enum MoveMode { Free, SlowDown, InPlace }
    [Serializable]
    public abstract class CharacterActionDefinition
    {
        public string name;
        public string trigger;
        public int layer;
        public MoveMode mode;
        public float coolDownTime;
        public float knockBackPower = 0;
        public Vector3 hitboxScaleofWeapon = Vector3.one;
        [Range(0f, 1f)] public float comboWindow = 0.4f; //de la ce procent din animatie accepta nextAction
        [Range(0f, 1f)] public float activeStart = 0f;
        [Range(0f, 1f)] public float activeEnd = 1f;
        [Range(0f,100f)] public float damage = 0f;
        public bool alwaysActive;
        public bool nonDamaging;
        public bool hasItsOwnMovement; 
        [System.NonSerialized] public int tagHash;
        
    }

    public enum PlayerActions
    {
        None = 0, Light = 1, Heavy = 2, Throw = 3, Ability = 4, LightPunch = 5,
        LightPunch2 = 6, LightKick3 = 7,GetHit=8,NonSemiCombat = 9, Charge = 10, Light2 = 11,
        Recall = 12, Teleport = 13, Block=14, HeavyFall = 15, Death=16
    }
    public enum EnemyActions
    {
        None = 0, Attack = 1, GetHit=2, Stomp=3, Roll = 4, Death=5, Special=6, Spin=8, SpawnAttack=9
    }
    [Serializable]
    public abstract class ActionDefinition<TAction> : CharacterActionDefinition
        where TAction : struct, Enum
    {
        public TAction action;
        public TAction nextAction;
    }
    [Serializable]
    public class PlayerActionDefinition : ActionDefinition<PlayerActions>
    {
        public bool passesNonSemiCombat;
        public bool allowsJump;
        public bool requiresGrounded;
    }
    [Serializable]
    public class EnemyActionDefinition : ActionDefinition<EnemyActions>
    {
        [Min(0f)] public float movementMultiplierOnOwnMovement = 1f;
        public List<Collider> hitboxes = new();
    }
}