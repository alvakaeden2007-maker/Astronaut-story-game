#include "StoryDoor.h"

#include "Components/StaticMeshComponent.h"
#include "Engine/CollisionProfile.h"
#include "Engine/GameInstance.h"
#include "StoryStateSubsystem.h"

AStoryDoor::AStoryDoor()
{
	PrimaryActorTick.bCanEverTick = true;

	USceneComponent* Hinge = CreateDefaultSubobject<USceneComponent>(TEXT("Hinge"));
	Hinge->SetMobility(EComponentMobility::Movable);
	RootComponent = Hinge;

	Pivot = CreateDefaultSubobject<USceneComponent>(TEXT("Pivot"));
	Pivot->SetMobility(EComponentMobility::Movable);
	Pivot->SetupAttachment(Hinge);

	DoorMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("DoorMesh"));
	DoorMesh->SetMobility(EComponentMobility::Movable);
	DoorMesh->SetupAttachment(Pivot);
	DoorMesh->SetCollisionProfileName(UCollisionProfile::BlockAllDynamic_ProfileName);
}

void AStoryDoor::BeginPlay()
{
	Super::BeginPlay();
	bIsOpen = bStartOpen;
	Alpha = bIsOpen ? 1.f : 0.f;
	Pivot->SetRelativeRotation(FRotator(0.f, OpenYaw * Alpha, 0.f));
}

bool AStoryDoor::IsLocked() const
{
	if (RequiredFlag.IsNone())
	{
		return false;
	}
	const UGameInstance* GI = GetGameInstance();
	const UStoryStateSubsystem* State = GI ? GI->GetSubsystem<UStoryStateSubsystem>() : nullptr;
	return !(State && State->HasFlag(RequiredFlag));
}

void AStoryDoor::SetOpen(bool bOpen)
{
	if (bOpen == bIsOpen)
	{
		return;
	}
	bIsOpen = bOpen;
	if (bIsOpen)
	{
		OnOpened.Broadcast(this);
	}
	else
	{
		OnClosed.Broadcast(this);
	}
}

void AStoryDoor::Interact_Implementation(AActor* InstigatorActor)
{
	if (!bIsOpen && IsLocked())
	{
		OnTriedLocked.Broadcast(this);
		return;
	}
	SetOpen(!bIsOpen);
}

FText AStoryDoor::GetInteractPrompt_Implementation() const
{
	if (!bIsOpen && IsLocked())
	{
		return LockedPrompt;
	}
	return bIsOpen ? ClosePrompt : OpenPrompt;
}

void AStoryDoor::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	const float Target = bIsOpen ? 1.f : 0.f;
	if (!FMath::IsNearlyEqual(Alpha, Target, 0.001f))
	{
		Alpha = FMath::FInterpTo(Alpha, Target, DeltaSeconds, OpenSpeed);
		// ease in-out so the swing starts and settles gently
		const float Eased = FMath::InterpEaseInOut(0.f, 1.f, Alpha, 2.f);
		Pivot->SetRelativeRotation(FRotator(0.f, OpenYaw * Eased, 0.f));
	}
}
